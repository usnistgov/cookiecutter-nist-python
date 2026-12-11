# Github actions setup

The following should be setup on the github page of the repo.

## Copier/cruft update

By default, the generated repo will have `.github/workflows/update-copier.yml`
or `.github/workflows/update-cruft.yml`. These will periodically check for
updates to the template and create a pr with changes. These require a token to
trigger `on: push` and `on: pull_request` workflows, and to update workflow
files. Create the token using one of the following:

- [Classic personal access token][PAT-classic] with `repo` and `workflows` scope
- [Fine-grained personal access token][PAT-fine] with `contents: write`,
  `pull_requests: write` and `workflows: write` permissions.

Also, [allow workflows to create pull requests][pr-from-workflows]

You'll also need to use add an environment `pull-request` under
`Settings -> Environments`.

Add the token to the github repo `pull-request`environment using either:

- Under `Settings -> Environments -> pull-request -> Environment secrets` add
  `PAT` with generated token.
- Use [github cli][gh]:

  ```bash
  gh secret set PAT --env pull-request
  ```

## Allow `pull_request_target` for `check-pr` workflow

The `check-pr.yml` workflow uses `pull_request_target` to add tags to the PR.
Allow this by setting a policy on github from `Setting -> Actions -> Policies`.
Activate a new policy for `.github/workflows/check-pr.yml` and select
`Restrict events` checkbox. Note that if applying to multiple repos, you can
create it once, export policy, then import into other repos.

## Trusted publishing

Generated repos use [trusted publishing] to release the code to [pypi] and
[test.pypi]. This requires defining the environments `pypi` and `test-pypi`,
which can be created under `Settings -> Environments` of the github repo.

## Rules

It is a good idea to setup a merge rule. This can be done under
`Settings -> Rules -> Rulesets`, using something like the following:

- Add `main` to `Target branches` using `Include by pattern`
- Select `Require status checks to pass`. Add `pre-commit.ci - pr` and
  `required-checks-pass` to the `Status checks that are required` list.

[pr-from-workflows]:
  https://github.blog/changelog/2022-05-03-github-actions-prevent-github-actions-from-creating-and-approving-pull-requests/
[gh]: https://cli.github.com/
[pypi]: https://pypi.org/
[test.pypi]: https://test.pypi.org/
[PAT-classic]:
  https://github.com/peter-evans/create-pull-request#:~:text=Classic-,Personal%20Access%20Token%20(PAT),-with%20repo%20scope
[PAT-fine]:
  https://github.com/peter-evans/create-pull-request#:~:text=Fine%2Dgrained-,Personal%20Access%20Token%20(PAT),-with%20contents%3A%20write
