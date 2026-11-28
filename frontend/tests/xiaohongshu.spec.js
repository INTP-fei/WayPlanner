import { test, expect } from '@playwright/test'
import { guideKeyword, xiaohongshuUrl } from '../src/travelLinks.js'
const spot = { id: 7, name: '西湖 & 花港#观鱼', city: '杭州', province: '浙江', tags: '自然山水', level: '5A', rating: 4.8, reference_price: '0.00', description: '景区资料', cover_image: '', is_favorited: false }
test.beforeEach(async ({ page, context }) => {
  await page.route('**/api/**', async route => {
    const path = new URL(route.request().url()).pathname
    const data = path === '/api/spots/7/' ? spot : path === '/api/spots/' ? { count: 1, results: [spot] } : path === '/api/comments/' ? { count: 0, results: [] } : { provinces: [], levels: [], prices: [] }
    await route.fulfill({ json: { code: 200, message: 'success', data } })
  })
  // Check the browser handoff without signing into or fetching third-party content.
  await context.route('https://www.xiaohongshu.com/**', route => route.fulfill({ contentType: 'text/html', body: '<title>External handoff verified</title>' }))
})
test('关键词中的中文和特殊字符完整编码', () => {
  const keyword = guideKeyword(spot)
  const url = new URL(xiaohongshuUrl(keyword))
  expect(url.origin).toBe('https://www.xiaohongshu.com')
  expect(url.searchParams.get('keyword')).toBe('杭州 西湖 & 花港#观鱼 旅游攻略')
})
test('景区卡片直接打开带关键词的新标签页', async ({ page }) => {
  await page.goto('/')
  const link = page.getByRole('link', { name: '景区详情 · 小红书网页版', exact: true })
  await expect(link).toHaveAttribute('target', '_blank')
  await expect(link).toHaveAttribute('rel', 'noopener noreferrer')
  const popupPromise = page.waitForEvent('popup')
  await link.click()
  const popup = await popupPromise; await popup.waitForLoadState()
  expect(new URL(popup.url()).searchParams.get('keyword')).toBe(guideKeyword(spot))
  await popup.close()
})
test('详情预填、切换主题和手动修改关键词', async ({ page }) => {
  await page.goto('/spots/7')
  const input = page.getByRole('textbox', { name: '小红书搜索关键词' })
  await expect(input).toHaveValue(guideKeyword(spot))
  await page.getByRole('button', { name: '门票预约', exact: true }).click()
  await expect(input).toHaveValue(guideKeyword(spot, '门票预约'))
  await input.fill('杭州 西湖 周末出游')
  const link = page.getByRole('link', { name: '打开小红书网页版查看详情', exact: true })
  const popupPromise = page.waitForEvent('popup'); await link.click()
  const popup = await popupPromise; await popup.waitForLoadState()
  expect(new URL(popup.url()).searchParams.get('keyword')).toBe('杭州 西湖 周末出游')
  await popup.close()
  await expect(page).toHaveURL(/\/spots\/7$/)
})
