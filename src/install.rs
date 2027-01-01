//! Copy skill folders into an agent's native skills directory.

use crate::export::{ExportError, source_entries};
use crate::skill::{Skill, SkillError, load_skill};
use std::fs;
use std::path::{Path, PathBuf};

#[derive(Debug, Clone, Copy, PartialEq, Eq, clap::ValueEnum)]
pub enum Target {
    /// .agents/skills (read by Codex, Cursor, Copilot, Gemini CLI, Windsurf)
    Agents,
    Claude,
    Cline,
    /// same as agents
    Codex,
    Cursor,
    Copilot,
    Gemini,
    Windsurf,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, clap::ValueEnum)]
pub enum Scope {
    Project,
    User,
}

/// Skills directory relative to the project root (project scope) or home (user scope).
pub fn skills_subdir(target: Target, scope: Scope) -> &'static str {
    use {Scope::*, Target::*};
    match (target, scope) {
        (Agents | Codex, _) | (Windsurf, User) => ".agents/skills",
        (Claude, _) => ".claude/skills",
        (Cline, _) => ".cline/skills",
        (Cursor, _) => ".cursor/skills",
        (Copilot, Project) => ".github/skills",
        (Copilot, User) => ".copilot/skills",
        (Gemini, _) => ".gemini/skills",
        (Windsurf, Project) => ".windsurf/skills",
    }
}

#[derive(Debug, thiserror::Error)]
pub enum InstallError {
    #[error("{0} already exists (use --force to replace it)")]
    Exists(PathBuf),
    #[error("{0}: destination exists but is not a regular directory")]
    UnsafeDestination(PathBuf),
    #[error(
        "{path}: replacement failed and backup could not be restored; retained staging at {backup}: {source}"
    )]
    Recovery {
        path: PathBuf,
        backup: PathBuf,
        source: std::io::Error,
    },
    #[error(transparent)]
    Export(#[from] ExportError),
    #[error(transparent)]
    Skill(#[from] SkillError),
    #[error("{path}: {source}")]
    Io {
        path: PathBuf,
        source: std::io::Error,
    },
}

/// Copies each skill folder to `<dest>/<name>`. Existing folders are replaced only with `force`.
/// All source copies complete before replacement. A failed individual replacement
/// restores its old directory when possible; earlier completed replacements remain.
/// Returns the installed folders.
pub fn install(skills: &[Skill], dest: &Path, force: bool) -> Result<Vec<PathBuf>, InstallError> {
    let io = |path: &Path| {
        let path = path.to_path_buf();
        move |source| InstallError::Io { path, source }
    };
    let destination_exists = |target: &Path| -> Result<bool, InstallError> {
        match fs::symlink_metadata(target) {
            Ok(meta) if !meta.is_dir() => {
                Err(InstallError::UnsafeDestination(target.to_path_buf()))
            }
            Ok(_) if !force => Err(InstallError::Exists(target.to_path_buf())),
            Ok(_) => Ok(true),
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => Ok(false),
            Err(e) => Err(io(target)(e)),
        }
    };
    for sk in skills {
        destination_exists(&dest.join(sk.name()))?;
    }
    fs::create_dir_all(dest).map_err(io(dest))?;
    // Prepare every new skill on the same filesystem before replacing anything.
    let work = tempfile::Builder::new()
        .prefix(".orchnes-install-")
        .tempdir_in(dest)
        .map_err(io(dest))?;
    let mut plan = Vec::new();
    for (index, sk) in skills.iter().enumerate() {
        let stage = work.path().join(format!("new-{index}")).join(sk.name());
        fs::create_dir_all(&stage).map_err(io(&stage))?;
        let entries = source_entries(&sk.dir)?;
        for directory in entries.empty_dirs {
            let relative = directory.strip_prefix(&sk.dir).map_err(|e| {
                io(&directory)(std::io::Error::new(std::io::ErrorKind::InvalidInput, e))
            })?;
            let to = stage.join(relative);
            fs::create_dir_all(&to).map_err(io(&to))?;
        }
        for file in entries.files {
            let relative = file
                .strip_prefix(&sk.dir)
                .map_err(|e| io(&file)(std::io::Error::new(std::io::ErrorKind::InvalidInput, e)))?;
            let to = stage.join(relative);
            if let Some(parent) = to.parent() {
                fs::create_dir_all(parent).map_err(io(parent))?;
            }
            fs::copy(&file, &to).map_err(io(&file))?;
        }
        let staged_skill = load_skill(&stage)?;
        if staged_skill.raw != sk.raw {
            return Err(io(&stage)(std::io::Error::new(
                std::io::ErrorKind::InvalidData,
                "skill document changed since loading",
            )));
        }
        plan.push((
            dest.join(sk.name()),
            stage,
            work.path().join(format!("old-{index}")),
        ));
    }
    let mut installed = Vec::new();
    for (target, stage, backup) in plan {
        let existed = destination_exists(&target)?;
        if existed {
            fs::rename(&target, &backup).map_err(io(&target))?;
        }
        if let Err(err) = fs::rename(&stage, &target) {
            if existed && let Err(source) = fs::rename(&backup, &target) {
                // Preserve the only known old copy on a failed restore.
                return Err(InstallError::Recovery {
                    path: target,
                    backup: work.keep(),
                    source,
                });
            }
            return Err(io(&target)(err));
        }
        installed.push(target);
    }
    Ok(installed)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::skill::load_all;

    #[test]
    fn paths_per_target() {
        assert_eq!(
            skills_subdir(Target::Codex, Scope::Project),
            ".agents/skills"
        );
        assert_eq!(
            skills_subdir(Target::Copilot, Scope::Project),
            ".github/skills"
        );
        assert_eq!(
            skills_subdir(Target::Copilot, Scope::User),
            ".copilot/skills"
        );
        assert_eq!(
            skills_subdir(Target::Windsurf, Scope::Project),
            ".windsurf/skills"
        );
        assert_eq!(
            skills_subdir(Target::Windsurf, Scope::User),
            ".agents/skills"
        );
        assert_eq!(skills_subdir(Target::Claude, Scope::User), ".claude/skills");
    }

    #[test]
    fn installation_preserves_explicit_empty_reference_directory() {
        let tmp = tempfile::tempdir().unwrap();
        let src = tmp.path().join("skills/demo");
        fs::create_dir_all(src.join("references/types")).unwrap();
        fs::write(
            src.join("SKILL.md"),
            "---\nname: demo\ndescription: D.\n---\nSee `references/types/`.\n",
        )
        .unwrap();
        let skills = load_all(&tmp.path().join("skills")).unwrap();
        assert!(
            crate::validate::validate(&tmp.path().join("skills"))
                .unwrap()
                .errors
                .is_empty()
        );
        let destination = tmp.path().join("out");
        install(&skills, &destination, false).unwrap();
        assert!(destination.join("demo/references/types").is_dir());
    }

    #[test]
    fn forced_install_preserves_existing_skill_when_document_disappears() {
        let tmp = tempfile::tempdir().unwrap();
        let src = tmp.path().join("skills/demo");
        fs::create_dir_all(src.join("references")).unwrap();
        fs::write(
            src.join("SKILL.md"),
            "---\nname: demo\ndescription: D.\n---\nnew\n",
        )
        .unwrap();
        fs::write(src.join("references/ordinary.md"), "ordinary fixture").unwrap();
        let skills = load_all(&tmp.path().join("skills")).unwrap();
        let dest = tmp.path().join("out");
        fs::create_dir_all(dest.join("demo")).unwrap();
        fs::write(dest.join("demo/SKILL.md"), "existing content").unwrap();
        fs::remove_file(src.join("SKILL.md")).unwrap();
        assert!(install(&skills, &dest, true).is_err());
        assert_eq!(
            fs::read_to_string(dest.join("demo/SKILL.md")).unwrap(),
            "existing content"
        );
    }

    #[test]
    fn forced_install_preserves_existing_skill_when_source_disappears() {
        let tmp = tempfile::tempdir().unwrap();
        let src = tmp.path().join("skills/demo");
        fs::create_dir_all(&src).unwrap();
        fs::write(
            src.join("SKILL.md"),
            "---\nname: demo\ndescription: D.\n---\nnew\n",
        )
        .unwrap();
        let skills = load_all(&tmp.path().join("skills")).unwrap();
        let dest = tmp.path().join("out");
        fs::create_dir_all(dest.join("demo")).unwrap();
        fs::write(dest.join("demo/SKILL.md"), "existing content").unwrap();
        fs::remove_dir_all(&src).unwrap();
        assert!(install(&skills, &dest, true).is_err());
        assert_eq!(
            fs::read_to_string(dest.join("demo/SKILL.md")).unwrap(),
            "existing content"
        );
    }

    #[test]
    fn copies_folders_and_refuses_overwrite() {
        let tmp = tempfile::tempdir().unwrap();
        let src = tmp.path().join("skills/demo");
        fs::create_dir_all(src.join("references")).unwrap();
        fs::write(
            src.join("SKILL.md"),
            "---\nname: demo\ndescription: D.\n---\nx\n",
        )
        .unwrap();
        fs::write(src.join("references/r.md"), "ref").unwrap();
        let skills = load_all(&tmp.path().join("skills")).unwrap();
        let dest = tmp.path().join("out/.claude/skills");

        install(&skills, &dest, false).unwrap();
        assert_eq!(
            fs::read_to_string(dest.join("demo/references/r.md")).unwrap(),
            "ref"
        );

        fs::write(dest.join("demo/stale.md"), "old").unwrap();
        assert!(matches!(
            install(&skills, &dest, false),
            Err(InstallError::Exists(_))
        ));
        install(&skills, &dest, true).unwrap();
        assert!(!dest.join("demo/stale.md").exists());
    }
}
