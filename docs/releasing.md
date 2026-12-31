# Maintainer release procedure

Update Python version, spec release, RPM guard, PKGBUILD version, AppStream, guides, notes and README links together. Keep the tagline "Your day, in parallel." under the title of the release notes. Refresh the release image with `cd website && npm run brand -- "$TAG"`, commit docs/brand/release.png and use it in release posts. Use a clean checkout. Run make check before committing and make packages before tagging. Review all tracked paths and scan all history for secrets. Verify the owner, visibility, license, intended branch and tests before pushing.

The checks workflow runs on main, PRs, manual dispatch and version tags. It has read-only repository access. The bundle requires all test and transaction jobs. Review coverage and skips, verify staged archives and keep native observations separate. A tag alone cannot publish.

For an approved candidate use a fresh directory and the successful run for the exact approved commit. Replace RUN_ID and TAG with reviewed values. Check the tag resolves to the same commit. Never move a published tag. Download links and filenames in the README and guides point at the newest published release. Change them in the last commit before tagging, never earlier, because main is public.

```sh
gh run download "$RUN_ID" -n release -D reviewed
(cd reviewed && sha256sum -c SHA256SUMS)
gh release create "$TAG" --verify-tag --draft --prerelease --notes-file docs/release-notes.md reviewed/*
gh release edit "$TAG" --draft=false --prerelease --latest=false
```

Inspect draft attachments before the edit. Download again anonymously after publication and compare checksums against the reviewed bundle. Verify README links and that GitHub marks the release as a prerelease.

Publishing also starts the website release workflow. It commits the new download manifest to main and the site redeploys. Move Unreleased under the new version in CHANGELOG.md and update the setup guide filenames first. See the [website guide](../website/README.md).
