# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- `csm` CLI: `list`, `show`, `delete`, `restore`, `purge` subcommands.
- `claude-sessions` TUI: split-pane session browser with `D`-to-delete.
- Claude Code plugin with a conversational `/sessions` command.
- Shared core library for discovering, previewing, and (reversibly) deleting
  Claude Code sessions stored under `~/.claude/projects/`.
- Reversible trash at `~/.claude/.session-trash/` with 30-day retention.
- Protection for the currently running session (`CLAUDE_CODE_SESSION_ID`).
