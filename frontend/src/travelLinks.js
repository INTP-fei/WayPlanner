// External content remains on Xiaohongshu; the user's browser owns its login session.
export function guideKeyword(spot, topic = '旅游攻略') {
  return [spot.city, spot.name, topic].filter(Boolean).map(value => String(value).trim()).join(' ')
}

export function xiaohongshuUrl(keyword) {
  const url = new URL('https://www.xiaohongshu.com/search_result')
  url.searchParams.set('keyword', keyword)
  url.searchParams.set('source', 'web_explore_feed')
  return url.href
}
