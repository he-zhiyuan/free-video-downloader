/** 格式化 AI 总结试用额度文案（始终带 used/limit 或 remaining/limit） */

export function getTrialCounts(quota) {
  if (!quota || quota.is_pro) {
    return { limit: 0, used: 0, remaining: 0, isGuest: false }
  }
  const isGuest = !!quota.is_guest
  const limit = quota.trial_limit ?? (isGuest ? 1 : 3)
  const used =
    typeof quota.trial_used === 'number'
      ? quota.trial_used
      : Math.max(0, limit - (quota.trial_remaining ?? 0))
  const remaining =
    typeof quota.trial_remaining === 'number'
      ? quota.trial_remaining
      : Math.max(0, limit - used)
  return { limit, used, remaining, isGuest }
}

/** 面板顶部/空态：当前额度状态 */
export function formatTrialQuotaHint(quota) {
  const { limit, used, remaining, isGuest } = getTrialCounts(quota)
  if (!limit && !isGuest) return ''

  if (remaining > 0) {
    if (isGuest) {
      return `访客免费试用剩余 ${remaining}/${limit} 次（登录后可享 3 次）`
    }
    return `免费试用剩余 ${remaining}/${limit} 次（已用 ${used}/${limit} 次）`
  }

  if (isGuest) {
    return `访客免费试用已用完（${used}/${limit} 次），登录可享 3 次或升级 Pro`
  }
  return `免费试用已用完（${used}/${limit} 次），升级 Pro 解锁无限 AI 总结`
}

/** 单次总结成功后：消耗反馈 */
export function formatTrialAfterUse(quota) {
  const { limit, used, remaining, isGuest } = getTrialCounts(quota)
  if (!limit && !isGuest) return ''

  if (remaining > 0) {
    return `本次已消耗 1 次额度，剩余 ${remaining}/${limit} 次`
  }

  if (isGuest) {
    return `访客试用额度已用完（${used}/${limit} 次），登录或升级 Pro 继续使用`
  }
  return `免费试用额度已用完（${used}/${limit} 次），升级 Pro 继续使用`
}

/** 按钮短文案 */
export function formatTrialButtonSuffix(quota) {
  const { limit, remaining, isGuest } = getTrialCounts(quota)
  if (!limit || remaining <= 0) return ''
  if (isGuest) return `（${remaining}/${limit}）`
  return `（剩余 ${remaining}/${limit}）`
}
