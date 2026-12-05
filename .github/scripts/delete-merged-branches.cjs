function eligibleMergedBranches({ open, closed, branches, defaultBranch, repository }) {
  const active = new Set(open.flatMap(pr => [pr.base.ref, pr.head.ref]))
  const heads = new Map(branches.map(branch => [branch.name, branch.commit.sha]))
  return [...new Set(closed.filter(pr =>
    pr.merged_at &&
    pr.head.repo?.full_name === repository &&
    pr.head.ref !== defaultBranch &&
    !active.has(pr.head.ref) &&
    heads.get(pr.head.ref) === pr.head.sha
  ).map(pr => pr.head.ref))]
}

async function deleteMergedBranches({ github, context, core }) {
  const { owner, repo } = context.repo
  const { data: { default_branch: defaultBranch } } = await github.rest.repos.get({ owner, repo })
  const [open, closed, branches] = await Promise.all([
    github.paginate(github.rest.pulls.list, { owner, repo, state: 'open', per_page: 100 }),
    github.paginate(github.rest.pulls.list, { owner, repo, state: 'closed', per_page: 100 }),
    github.paginate(github.rest.repos.listBranches, { owner, repo, per_page: 100 })
  ])
  const eligible = eligibleMergedBranches({
    open, closed, branches, defaultBranch, repository: `${owner}/${repo}`
  })
  for (const branch of eligible) {
    try {
      await github.rest.git.deleteRef({ owner, repo, ref: `heads/${branch}` })
      core.info(`Deleted merged branch: ${branch}`)
    } catch (error) {
      if (error.status !== 404) throw error
    }
  }
}

module.exports = { eligibleMergedBranches, deleteMergedBranches }
