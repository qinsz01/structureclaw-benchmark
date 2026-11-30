// Presentation only: never replace the retained grade or infer structural safety.
export const turnStatus = (grade) =>
  grade.passed === true ? 'pass' : grade.passed === false ? 'fail' : 'pending';

export const caseStatus = (turns, model) =>
  turns.some((turn) => turnStatus(turn[model].grade) === 'fail')
    ? 'fail'
    : turns.some((turn) => turnStatus(turn[model].grade) === 'pending')
      ? 'pending'
      : 'pass';

export const candidateCause = (candidate) =>
  turnStatus(candidate.grade) !== 'fail'
    ? null
    : candidate.scopeNotice
      ? 'candidate_reporting'
      : candidate.attribution?.historicalOnly
        ? null
        : candidate.attribution?.primaryCause;

export function gradeSummary(grade) {
  const review = grade.reportReview;
  const labels = { verified: '已核实', contradicted: '发现不符', needs_review: '待审' };
  return {
    status: turnStatus(grade),
    numerical: !Object.hasOwn(grade, 'numericalPassed')
      ? null
      : grade.numericalPassed === true
        ? '数值判定：通过'
        : grade.numericalPassed === false
          ? '数值判定：未通过（保留原始评分值）'
          : '数值判定：未定',
    report: review
      ? `主要验算报告核验：${labels[review.status] || review.status}`
      : '主要验算报告：未见独立整份核验结论',
    reportReason: review?.reason || '',
    notices: [
      ...(turnStatus(grade) === 'pending' ? ['结果尚待核验，不计为通过或候选错误。'] : []),
      ...(grade.publicReportScopeAudit?.mode === 'legacy-unscoped-report'
        ? ['旧公开报告口径受注册来源范围限制；数值判定与独立报告核验状态分别列示。']
        : []),
      ...(grade.legacyPublicViewAudit?.strictMainFailureIsNotAloneFinalCandidateBlame === true
        ? [
            '存在旧公开条件分支：strict-main 失败项仅为诊断，不能单独据此认定候选错误、截面不安全或完整规范不符合。',
          ]
        : []),
    ],
  };
}
