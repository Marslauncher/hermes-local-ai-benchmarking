"""Offline regression checks for source normalization and update history."""

import importlib.util
from pathlib import Path
from unittest import TestCase, mock


MODULE = Path(__file__).with_name("check-sources.py")
SPEC = importlib.util.spec_from_file_location("source_watch", MODULE)
WATCH = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(WATCH)


class SourceWatchTests(TestCase):
    def test_normalizes_repository_and_deep_link(self):
        pull = WATCH.normalize("https://github.com/ml-explore/mlx-lm/pull/477#discussion")
        raw = WATCH.normalize("https://raw.githubusercontent.com/ml-explore/mlx-lm/abc1234/README.md")
        clone = WATCH.normalize("https://github.com/ml-explore/mlx-lm.git")
        self.assertEqual(pull["key"], raw["key"])
        self.assertEqual(clone["key"], raw["key"])
        self.assertEqual(pull["ref"], "refs/pull/477/head")
        self.assertEqual(raw["pin"], "abc1234")

    def test_github_uses_authenticated_api_for_branch_tag_and_pull(self):
        base = "https://api.github.com/repos/Owner/Repo"
        entry = {"name": "Owner/Repo", "tracking_refs": ["refs/pull/10/head", "refs/tags/v2.0", "refs/heads/feature/x", "release-branch", "removed"]}
        responses = {
            "": {"full_name": "Owner/Repo", "private": False, "default_branch": "main"},
            "/commits/main": {"sha": "main-sha"},
            "/tags?per_page=100": [{"name": "v1.9", "commit": {"sha": "old-sha"}}],
            "/releases?per_page=8": [{"tag_name": "v2.0", "published_at": "2026-12-18T00:00:00Z", "prerelease": False}],
            "/git/ref/tags/v2.0": {"object": {"type": "tag", "sha": "tag-object"}},
            "/git/tags/tag-object": {"object": {"type": "commit", "sha": "release-sha"}},
            "/pulls/10": {"head": {"sha": "pull-sha"}},
            "/git/ref/heads/feature%2Fx": {"object": {"type": "commit", "sha": "feature-sha"}},
            "/git/ref/heads/release-branch": {"object": {"type": "commit", "sha": "branch-sha"}},
        }

        def fetch(url, token):
            self.assertEqual(token, "authenticated")
            self.assertTrue(url.startswith(base))
            value = responses.get(url.removeprefix(base))
            return value, url, None if value is not None else "HTTP 404"

        with mock.patch.object(WATCH, "fetch_json", side_effect=fetch):
            snapshot, errors = WATCH.git_snapshot(entry, "authenticated")
        self.assertEqual(errors, [])
        self.assertEqual(snapshot["head"], "main-sha")
        self.assertEqual(snapshot["stable_release"]["revision"], "release-sha")
        self.assertEqual(snapshot["latest_tag"], {"version": "v2.0", "revision": "release-sha"})
        self.assertEqual(snapshot["tracked_refs"], {"refs/pull/10/head": "pull-sha", "refs/tags/v2.0": "release-sha",
                                                      "refs/heads/feature/x": "feature-sha", "release-branch": "branch-sha"})
        self.assertEqual(snapshot["unresolved_refs"], ["removed"])

    def test_github_requires_token_and_public_metadata(self):
        entry = {"name": "Owner/Repo", "tracking_refs": []}
        with mock.patch.object(WATCH, "fetch_json") as fetch:
            self.assertEqual(WATCH.git_snapshot(entry, None)[0], {})
            fetch.assert_not_called()
        with mock.patch.object(WATCH, "fetch_json", return_value=({"private": True}, "", None)) as fetch:
            snapshot, errors = WATCH.git_snapshot(entry, "authenticated")
            self.assertEqual(snapshot, {})
            self.assertEqual(errors, ["Repository is no longer public"])
            fetch.assert_called_once()

    def test_partial_ref_outage_keeps_previously_verified_refs(self):
        earlier = {"current": {"head": "old", "tracked_refs": {"branch": "branch-old", "pull": "pull-old"}}}
        partial = {"head": "new", "tracked_refs": {"branch": "branch-new"}}
        with mock.patch.object(WATCH, "git_snapshot", return_value=(partial, ["API rate limit"])):
            row = WATCH.checked({"kind": "github"}, earlier, "authenticated")
        self.assertEqual(row["status"], "Partial")
        self.assertEqual(row["current"]["tracked_refs"], {"branch": "branch-new", "pull": "pull-old"})

    def test_tracks_hub_repository_types_and_named_revisions(self):
        space = WATCH.normalize("https://huggingface.co/spaces/Owner/Demo/tree/dev")
        self.assertEqual(space["key"], "space:Owner/Demo")
        self.assertEqual(space["ref"], "dev")
        model = WATCH.normalize("https://huggingface.co/Owner/Model/resolve/ff12345/model.gguf")
        self.assertEqual(model["key"], "model:Owner/Model")
        self.assertEqual(model["pin"], "ff12345")
        self.assertIsNone(WATCH.normalize("https://huggingface.co/docs/hub/api"))

    def test_hub_snapshot_preserves_canonical_case(self):
        entry = {"kind": "model", "name": "IncoAI/Example", "url": "https://huggingface.co/IncoAI/Example", "tracking_refs": []}
        response = {"id": "incoai/Example", "sha": "1234567", "lastModified": "2026-12-18T00:00:00Z"}
        with mock.patch.object(WATCH, "fetch_json", return_value=(response, entry["url"], None)):
            snapshot, errors = WATCH.hub_snapshot(entry)
        self.assertEqual(errors, [])
        self.assertEqual(snapshot["canonical_url"], "https://huggingface.co/incoai/Example")
        self.assertEqual(snapshot["head"], "1234567")

    def test_keeps_versions_across_failed_check(self):
        entry = {"kind": "model"}
        earlier = {"current": {"head": "abce1234"}, "verified_at": "2026-12-15T12:00:00Z", "highlight": True}
        with mock.patch.object(WATCH, "hub_snapshot", return_value=({}, ["Hub: HTTP 401"])):
            row = WATCH.checked(entry, earlier, None)
        self.assertEqual(row["status"], "Check failed")
        self.assertEqual(row["current"], earlier["current"])
        self.assertEqual(row["verified_at"], earlier["verified_at"])
        self.assertTrue(row["highlight"])

    def test_updates_and_clean_checks_set_highlight(self):
        with mock.patch.object(WATCH, "hub_snapshot", return_value=({"head": "new-rev"}, [])):
            earlier = {"current": {"head": "old-rev"}}
            row = WATCH.checked({"kind": "model"}, earlier, None)
            latest = WATCH.checked({"kind": "model"}, row, None)
        self.assertEqual(row["status"], "Updated")
        self.assertEqual(row["previous"]["head"], "old-rev")
        self.assertTrue(row["highlight"])
        self.assertFalse(latest["highlight"])
        self.assertEqual(latest["status"], "Current")

    def test_partial_release_outage_keeps_the_verified_commit(self):
        release = {"version": "v1", "revision": "abc1234"}
        before = {"current": {"head": "def1234", "latest_release": release}}
        partial = {"latest_release": {"version": "v1", "revision": None}}
        with mock.patch.object(WATCH, "git_snapshot", return_value=(partial, ["Git unavailable"])):
            row = WATCH.checked({"kind": "github"}, before, None)
        self.assertEqual(row["current"]["latest_release"], release)
        self.assertEqual(row["current"]["head"], "def1234")
        self.assertFalse(row["highlight"])

    def test_coalesces_aliases_and_keeps_deep_links(self):
        canonical = "https://github.com/Example/Current"
        rows = [
            {"key": "github:example/current", "url": canonical,
             "current": {"canonical_url": canonical, "head": "example"}, "references": [canonical]},
            {"key": "github:example/original", "url": "https://github.com/Example/Original",
             "current": {"canonical_url": canonical, "tracked_refs": {"refs/pull/1/head": "head"}},
             "references": ["https://github.com/Example/Original/pull/1"]},
        ]
        for row in rows:
            row.update(referenced_in=[], tracking_refs=[], pins=[])
        result, = WATCH.coalesce(rows)
        self.assertEqual(result["key"], "github:example/current")
        self.assertEqual(len(result["references"]), 2)
        self.assertEqual(result["current"]["tracked_refs"], {"refs/pull/1/head": "head"})
