# Release a version

> Status: current · Owner: Rex57 · Reviewed: 2026-12-23

Commit: e01972646adeacf01809946bb6b03097b97fda56

This guide is for the owner of TecBase. It makes a new version that `tecbase update` and the one line of the setup then install.

A version tag on GitHub starts the release (confirmed: .github/workflows/release.yml:7). The release builds the image, checks it, and pushes it to the private registry as `<version>` and `latest` (confirmed: deploy/release.sh:60). The image also holds the `tecbase` command of that version (confirmed: Dockerfile:37-38). GitHub tests the build in each test run (confirmed: .github/workflows/test.yml:81). The first release, 1.0.0, ran from the Mac on 2026-12-19. Release 1.0.1 ran on GitHub on 2026-12-23, in about one minute (not confirmed: run 51207287703 of release.yml).

**The package must stay private.** It holds the code of TecBase. The release asks the registry first whether anyone can read the package, and stops when that is so (confirmed: deploy/release.sh:13).

## Release

1. Test the commit. On the Mac:

   ```bash
   dev/github-test.sh <commit>
   ```

   A release refuses a commit with no passed test run (confirmed: deploy/release.sh:36).
2. Choose the number: higher than each version before it.
   The version in `addons/tecbase/__manifest__.py` must fit it before the test of step 1: `20.0.` and the number, for example `20.0.1.0.1` for 1.0.1. With the old number, a server on an older TecBase takes a daily backup of the newer one, because a daily backup names only its module versions (confirmed: deploy/tecbase.sh:729-735).
3. Put the tag on that commit, and push the tag:

   ```bash
   git tag v1.0.1 <commit>
   git push origin v1.0.1
   ```

4. Watch the run with the name `release` on the **Actions** page of the repo on GitHub.
5. Wait for its last line: `Released ghcr.io/rex57/tecbase:1.0.1, also as latest.` When a higher version exists, `latest` stays on that one, and the line says so (confirmed: deploy/release.sh:66).
6. Open the package `tecbase` on GitHub, in the **Packages** of `Rex57`. It must say **Private**.
7. [Update one Business](update-a-business.md), and then the others.

## The first release

The repo is public, so GitHub can make the new package public. Then the release stops, before it pushes anything of TecBase, with this line (confirmed: deploy/release.sh:23):

```text
Anyone can read ghcr.io/rex57/tecbase: nothing of TecBase pushed. ...
```

Do not try to make that package private: delete it, and make it again from the Mac. Do it at once. GitHub does not let you delete a public package when one of its versions has more than 5,000 downloads ([GitHub's page](https://docs.github.com/en/packages/learn-github-packages/deleting-and-restoring-a-package)).

1. On GitHub, open the package `tecbase`, then **Package settings**, then **Delete this package**. It holds only a small test image.
2. Make a token: the steps of [Make the registry token](set-up-a-business.md#make-the-registry-token), but tick **write:packages**. Keep it for the Host only. It never goes to a server.
3. On the Mac, log in to the registry. Copy the command, because `ghrc.io` is a fake address that can steal the token. The password is the token:

   ```bash
   container registry login ghcr.io --username Rex57
   ```

4. Get the code of the tag, in a checkout with no changes:

   ```bash
   git checkout v1.0.0
   ```

5. Run the release:

   ```bash
   deploy/release.sh 1.0.0
   ```

6. Check that the package says **Private**.
7. Open **Package settings**, then **Manage Actions access**. Add the repo `tecbase-prototype` with the role **Write**. Without this, the next release on GitHub cannot push.

Steps 1 to 5 made release 1.0.0 on 2026-12-19. After it, the registry refused a read without a login. Step 7 is done too: on 2026-12-22 the repo had the role **Write** on the package (not confirmed: the owner's picture of the package settings). Release 1.0.1 used this role, and the package stayed private: the registry still refuses a read without a login (not confirmed: a check by hand on 2026-12-23).

## When a release stops

Each stop before the last push leaves the servers as they are: they change only with `tecbase update`.

| The line | What to do |
|---|---|
| `This commit has no passed run of test.yml: nothing built. ...` | Run the command of the line. Then start the release again on the **Actions** page (**Re-run jobs**) |
| `This commit has not the tag ...` | On the Mac: check out the tag |
| `This checkout has changes that are not in ...` | On the Mac: use a clean checkout |
| `ghcr.io does not say whether anyone can read ...` | Try again later |
| A line with `denied`, at the step `push a tiny image ...` | On GitHub: check step 7 of [The first release](#the-first-release), then **Re-run jobs**. Or make the release on the Mac, with steps 2 to 5 of that part and the new number (inferred: the registry's answer to a push with no right) |

## Related pages

- [Update a Business](update-a-business.md)
- [Environments](environments.md)
