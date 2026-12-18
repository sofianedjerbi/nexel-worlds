// Conventional Commits (https://www.conventionalcommits.org), as @commitlint/config-conventional,
// except body and footer lines may be long: the history's bodies are written as paragraphs.
// Dependabot's commits are skipped: it writes 'Bump ...' with a capital (subject-case) and its
// messages can't be changed; it signs each one off as dependabot[bot]. Every other commit keeps every rule.
export default {
  extends: ['@commitlint/config-conventional'],
  ignores: [(message) => /^Signed-off-by: dependabot\[bot\] <support@github\.com>$/m.test(message)],
  rules: {
    'body-max-line-length': [0],
    'footer-max-line-length': [0],
  },
};
