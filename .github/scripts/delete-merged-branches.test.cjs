const assert = require('node:assert/strict')
const { test, mock } = require('node:test')
const { eligibleMergedBranches, deleteMergedBranches } = require('./delete-merged-branches.cjs')

const repository = 'ertanturan/sabl-pdf'
const merged = ref => ({ merged_at: '2026-12-05', head: { ref, sha: 'a1', repo: { full_name: repository } } })
const branch = (name, sha = 'a1') => ({ name, commit: { sha } })

function setup({ open = [], closed = [], branches = [] }) {
  const paginate = mock.fn()
  paginate.mock.mockImplementationOnce(async () => open, 0)
  paginate.mock.mockImplementationOnce(async () => closed, 1)
  paginate.mock.mockImplementationOnce(async () => branches, 2)
  const deleteRef = mock.fn(async () => ({}))
  const github = {
    paginate,
    rest: {
      repos: { get: mock.fn(async () => ({ data: { default_branch: 'master' } })), listBranches: mock.fn() },
      pulls: { list: mock.fn() },
      git: { deleteRef }
    }
  }
  const context = { repo: { owner: 'ertanturan', repo: 'sabl-pdf' } }
  const core = { info: mock.fn() }
  return { github, context, core, deleteRef }
}

test('selects merged local branch at its original head', () => {
  const options = { open: [], closed: [merged('feat/complete')], branches: [branch('feat/complete')], defaultBranch: 'master', repository }

  const result = eligibleMergedBranches(options)

  assert.deepEqual(result, ['feat/complete'])
})

test('preserves the base and head of open stacked pull requests', () => {
  const options = {
    open: [{ base: { ref: 'feat/parent' }, head: { ref: 'feat/child' } }],
    closed: [merged('feat/parent'), merged('feat/child')],
    branches: [branch('feat/parent'), branch('feat/child')],
    defaultBranch: 'master', repository
  }

  const result = eligibleMergedBranches(options)

  assert.deepEqual(result, [])
})

test('preserves a branch that has new commits since its merged PR', () => {
  const options = {
    open: [], closed: [merged('feat/reused')], branches: [branch('feat/reused', 'a2')],
    defaultBranch: 'master', repository
  }

  const result = eligibleMergedBranches(options)

  assert.deepEqual(result, [])
})

test('ignores unmerged, forked, and default branches', () => {
  const options = {
    open: [],
    closed: [
      { ...merged('feat/unmerged'), merged_at: null },
      { ...merged('feat/fork'), head: { ref: 'feat/fork', sha: 'a1', repo: { full_name: 'other/repo' } } },
      merged('master')
    ],
    branches: [branch('feat/unmerged'), branch('feat/fork'), branch('master')],
    defaultBranch: 'master', repository
  }

  const result = eligibleMergedBranches(options)

  assert.deepEqual(result, [])
})

test('deletes each eligible branch once', async () => {
  const fixture = setup({ closed: [merged('feat/complete'), merged('feat/complete')], branches: [branch('feat/complete')] })

  await deleteMergedBranches(fixture)

  assert.equal(fixture.deleteRef.mock.callCount(), 1)
  assert.deepEqual(fixture.deleteRef.mock.calls[0].arguments[0], { owner: 'ertanturan', repo: 'sabl-pdf', ref: 'heads/feat/complete' })
})

test('reports deletion permission failures instead of silently ignoring them', async () => {
  const fixture = setup({ closed: [merged('feat/protected')], branches: [branch('feat/protected')] })
  fixture.deleteRef.mock.mockImplementationOnce(async () => { throw Object.assign(new Error('protected'), { status: 422 }) })

  await assert.rejects(deleteMergedBranches(fixture), /protected/)

  assert.equal(fixture.deleteRef.mock.callCount(), 1)
})

test('handles an already-deleted branch without failure', async () => {
  const fixture = setup({ closed: [merged('feat/complete')], branches: [branch('feat/complete')] })
  fixture.deleteRef.mock.mockImplementationOnce(async () => { throw Object.assign(new Error('missing'), { status: 404 }) })

  await deleteMergedBranches(fixture)

  assert.equal(fixture.deleteRef.mock.callCount(), 1)
})
