# Release review

1. Run sh tools/readiness.sh from the repository root in an isolated checkout with no production credentials.
2. Use synthetic fixtures to check capture, eligibility, stale closing dates and draft status. Verify that only sync_tracker.py produces the workbook. Keep applications human-supervised.
3. Record environment, commit, test output and any skipped checks in the review. Stop on failure.
4. Review the diff before any merge. Obtain separate approval for deployment. If regression occurs, revert the reviewed commit in a new branch and repeat the checks.
