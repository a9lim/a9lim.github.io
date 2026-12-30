# draft/

Unpublished content, read only when `DRAFTS=1` (`./dev.sh` sets it; `./deploy.sh` and `npm test` clear it). It mirrors `content/` file for file (`draft/posts/`, `draft/slop/`, `draft/projects/`, `draft/home/`), and a draft shadows the `content/` file with the same slug. The build validates drafts' frontmatter as it does `content/`'s; a draft project card needs `planned: true` unless its submodule exists. Draft posts carry a `draft` badge. Publishing is moving the file into `content/`, a plain `mv` since git doesn't track it here.

Everything here but this README is gitignored, so drafts exist only on this machine, with no copy in git, and `git clean -fdx` deletes them.
