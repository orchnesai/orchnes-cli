//! The checks of orchnes-360' `scripts/validate.py`, reimplemented in Rust.
//!
//! Repo-level checks (evals file present, skill listed in README.md) run only when
//! the skills folder's parent contains an `evals/` folder or a `README.md`.

use crate::skill::{self, SkillError};
use std::fs;
use std::path::Path;

/// Keep SKILL.md lean; detail belongs in references/.
pub const MAX_LINES: usize = 500;

pub struct Report {
    pub checked: usize,
    pub errors: Vec<String>,
}

pub fn validate(skills_dir: &Path) -> Result<Report, SkillError> {
    let dirs = skill::skill_dirs(skills_dir)?;
    let root = skills_dir.parent().unwrap_or(Path::new("."));
    let readme = fs::read_to_string(root.join("README.md")).ok();
    let evals = root.join("evals");
    let evals = evals.is_dir().then_some(evals);
    let mut errors: Vec<String> = dirs
        .iter()
        .flat_map(|d| check_skill(d, readme.as_deref(), evals.as_deref()))
        .collect();
    if dirs.is_empty() {
        errors.push("no skill directories found".into());
    }
    Ok(Report {
        checked: dirs.len(),
        errors,
    })
}

fn check_skill(dir: &Path, readme: Option<&str>, evals: Option<&Path>) -> Vec<String> {
    let folder = dir.file_name().unwrap_or_default().to_string_lossy();
    if crate::export::files_under(dir).is_err() {
        return vec![format!(
            "{folder}: source tree contains unreadable or nonregular entries"
        )];
    }
    let Ok(text) = fs::read_to_string(dir.join("SKILL.md")) else {
        return vec![format!("{folder}: SKILL.md missing")];
    };
    let fm = skill::split_frontmatter(&text, &folder)
        .and_then(|(yaml, _)| skill::parse_frontmatter(yaml, &folder));
    let fm = match fm {
        Ok(fm) => fm,
        Err(e) => return vec![e.to_string()],
    };
    let mut errors: Vec<String> = skill::frontmatter_errors(&fm, &folder)
        .iter()
        .map(|e| e.to_string())
        .collect();
    if text.lines().count() > MAX_LINES {
        errors.push(format!("{folder}: SKILL.md over {MAX_LINES} lines"));
    }
    if let Some(evals) = evals
        && !evals.join(format!("{folder}.md")).exists()
    {
        errors.push(format!("{folder}: missing evals/{folder}.md"));
    }
    if let Some(readme) = readme
        && !readme.contains(&format!("skills/{folder}/SKILL.md"))
    {
        errors.push(format!("{folder}: not listed in README.md"));
    }
    for r in referenced_files(&text) {
        match reference_status(dir, r) {
            Ok(()) => (),
            Err(reason) => errors.push(format!("{folder}: referenced file {reason}: {r}")),
        }
    }
    errors
}

// Never mistake a directory or linked source for a regular referenced file.
fn reference_status(dir: &Path, file: &str) -> Result<(), &'static str> {
    let mut path = dir.to_path_buf();
    let mut parts = Path::new(file).components().peekable();
    while let Some(part) = parts.next() {
        let std::path::Component::Normal(name) = part else {
            return Err("unsafe");
        };
        path.push(name);
        let meta = fs::symlink_metadata(&path).map_err(|error| {
            if error.kind() == std::io::ErrorKind::NotFound {
                "missing"
            } else {
                "unreadable"
            }
        })?;
        if parts.peek().is_some() || file.ends_with('/') {
            if !meta.is_dir() {
                return Err("unsafe");
            }
        } else if !meta.is_file() {
            return Err("unsafe");
        }
    }
    Ok(())
}

/// Paths written as `` `references/...` `` (same as the regex `` `(references/[^`]+)` ``).
/// A `#section` anchor is a link into the file, not part of its name, so it is dropped.
pub fn referenced_files(text: &str) -> Vec<&str> {
    let mut found = Vec::new();
    let mut rest = text;
    while let Some(i) = rest.find("`references/") {
        let after = &rest[i + 1..];
        let Some(j) = after.find('`') else { break };
        let path = &after[..j];
        found.push(path.split_once('#').map_or(path, |(file, _)| file));
        rest = &after[j + 1..];
    }
    found
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn finds_backticked_references_only() {
        let text = "see `references/a.md`, not references/b.md, and `x` `references/c/d.md`";
        assert_eq!(
            referenced_files(text),
            vec!["references/a.md", "references/c/d.md"]
        );
        assert!(referenced_files("`references/unclosed").is_empty());
    }

    #[test]
    fn drops_section_anchors() {
        let text = "see `references/run.md#common-errors` and `references/run.md`";
        assert_eq!(
            referenced_files(text),
            vec!["references/run.md", "references/run.md"]
        );
    }

    fn write_skill(root: &Path, folder: &str, text: &str) {
        let dir = root.join("skills").join(folder);
        fs::create_dir_all(&dir).unwrap();
        fs::write(dir.join("SKILL.md"), text).unwrap();
    }

    #[test]
    fn reports_each_problem() {
        let tmp = tempfile::tempdir().unwrap();
        let root = tmp.path();
        write_skill(
            root,
            "ok",
            "---\nname: ok\ndescription: Fine.\n---\nSee `references/x.md`.\n",
        );
        fs::create_dir(root.join("skills/ok/references")).unwrap();
        fs::write(root.join("skills/ok/references/x.md"), "x").unwrap();
        let long = format!(
            "---\nname: bad\ndescription: Fine.\n---\n{}`references/gone.md`\n",
            "line\n".repeat(MAX_LINES)
        );
        write_skill(root, "bad", &long);
        write_skill(root, "nofm", "# nothing\n");
        fs::create_dir_all(root.join("skills/empty")).unwrap();

        let report = validate(&root.join("skills")).unwrap();
        assert_eq!(report.checked, 4);
        assert_eq!(
            report.errors,
            vec![
                "bad: SKILL.md over 500 lines",
                "bad: referenced file missing: references/gone.md",
                "empty: SKILL.md missing",
                "nofm: missing YAML frontmatter",
            ]
        );
    }

    #[test]
    fn accepts_windows_checkout_line_endings() {
        let tmp = tempfile::tempdir().unwrap();
        let root = tmp.path();
        write_skill(
            root,
            "crlf",
            "---\r\nname: crlf\r\ndescription: Fine.\r\n---\r\n\r\nSee `references/x.md`.\r\n",
        );
        fs::create_dir(root.join("skills/crlf/references")).unwrap();
        fs::write(root.join("skills/crlf/references/x.md"), "x").unwrap();
        write_skill(
            root,
            "bom",
            "\u{feff}---\nname: bom\ndescription: Fine.\n---\n",
        );
        let report = validate(&root.join("skills")).unwrap();
        assert_eq!(report.checked, 2);
        assert!(report.errors.is_empty(), "{:?}", report.errors);
    }

    #[cfg(unix)]
    #[test]
    fn unreferenced_nonregular_source_is_still_invalid() {
        let tmp = tempfile::tempdir().unwrap();
        let root = tmp.path();
        write_skill(root, "demo", "---\nname: demo\ndescription: Fine.\n---\n");
        let ordinary = root.join("ordinary.txt");
        fs::write(&ordinary, "ordinary fixture").unwrap();
        std::os::unix::fs::symlink(ordinary, root.join("skills/demo/linked.txt")).unwrap();
        assert!(!validate(&root.join("skills")).unwrap().errors.is_empty());
    }

    #[cfg(unix)]
    #[test]
    fn linked_reference_is_not_a_regular_source_file() {
        let tmp = tempfile::tempdir().unwrap();
        let root = tmp.path();
        write_skill(
            root,
            "demo",
            "---\nname: demo\ndescription: Fine.\n---\nSee `references/link.md`.\n",
        );
        let ordinary = root.join("ordinary.txt");
        fs::write(&ordinary, "ordinary fixture").unwrap();
        fs::create_dir(root.join("skills/demo/references")).unwrap();
        std::os::unix::fs::symlink(&ordinary, root.join("skills/demo/references/link.md")).unwrap();
        assert!(!validate(&root.join("skills")).unwrap().errors.is_empty());
    }

    #[test]
    fn explicit_directory_reference_is_supported() {
        let tmp = tempfile::tempdir().unwrap();
        let root = tmp.path();
        write_skill(
            root,
            "demo",
            "---\nname: demo\ndescription: Fine.\n---\nSee `references/types/`.\n",
        );
        fs::create_dir_all(root.join("skills/demo/references/types")).unwrap();
        let report = validate(&root.join("skills")).unwrap();
        assert!(report.errors.is_empty(), "{:?}", report.errors);
    }

    #[test]
    fn empty_catalog_is_not_a_successful_validation() {
        let tmp = tempfile::tempdir().unwrap();
        let dir = tmp.path().join("skills");
        fs::create_dir(&dir).unwrap();
        let report = validate(&dir).unwrap();
        assert_eq!(report.checked, 0);
        assert_eq!(report.errors.len(), 1);
    }

    #[test]
    fn repo_checks_apply_when_present() {
        let tmp = tempfile::tempdir().unwrap();
        let root = tmp.path();
        write_skill(root, "ok", "---\nname: ok\ndescription: Fine.\n---\n");
        fs::create_dir(root.join("evals")).unwrap();
        fs::write(root.join("README.md"), "# Skills\n").unwrap();
        let report = validate(&root.join("skills")).unwrap();
        assert_eq!(
            report.errors,
            vec!["ok: missing evals/ok.md", "ok: not listed in README.md"]
        );
    }
}
