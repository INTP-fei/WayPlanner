import { test, expect } from '@playwright/test'

test('无需先填天数，创建后逐日扩展并移除末尾空白日', async ({ page }) => {
  const trip = { id: 91, title: '慢慢规划的旅行', days: 1, owner: 1, owner_name: 'planner', is_public: false,
    members: [{ id: 1, username: 'planner' }], items: [], can_edit: true,
    budget: { total_cost: '0.00', per_person_cost: '0.00', participant_count: 1, categories: [] } }
  let created = false
  await page.addInitScript(() => localStorage.setItem('access', 'local-ui-test'))
  await page.route('**/api/**', async route => {
    const request = route.request(), path = new URL(request.url()).pathname
    let data = { count: 0, results: [] }
    if (path === '/api/me/') data = { id: 1, username: 'planner', role: 'user' }
    if (path === '/api/notifications/unread-count/') data = { count: 0 }
    if (path === '/api/trips/') {
      if (request.method() === 'POST') {
        const input = request.postDataJSON()
        expect(input.days).toBe(1)
        trip.title = input.title; created = true; data = trip
      } else data = { count: created ? 1 : 0, results: created ? [trip] : [] }
    }
    if (path === '/api/trips/91/') data = trip
    if (path === '/api/trips/91/days/') {
      trip.days += request.method() === 'POST' ? 1 : -1
      data = trip
    }
    await route.fulfill({ json: { code: 200, message: 'success', data } })
  })
  await page.goto('/trips')
  await page.getByRole('button', { name: '新建路书', exact: true }).click()
  const dialog = page.getByRole('dialog')
  await expect(dialog.getByText('天数没确定也没关系', { exact: true })).toBeVisible()
  await expect(dialog.getByRole('spinbutton')).toHaveCount(0)
  await dialog.getByLabel('路书标题').fill('慢慢规划的旅行')
  await dialog.getByRole('button', { name: '创建路书', exact: true }).click()
  await expect(page).toHaveURL(/\/trips\/91$/)
  await expect(page.getByRole('heading', { name: /DAY 1/ })).toBeVisible()
  await page.getByRole('button', { name: '添加新的一天', exact: true }).click()
  await expect(page.getByRole('heading', { name: /DAY 2/ })).toBeVisible()
  await page.reload()
  await expect(page.getByRole('heading', { name: /DAY 2/ })).toBeVisible()
  await page.getByRole('button', { name: '移除末尾空白日', exact: true }).click()
  await expect(page.getByRole('heading', { name: /DAY 2/ })).toHaveCount(0)
  await expect(page.getByRole('heading', { name: /DAY 1/ })).toBeVisible()
  await expect(page.getByRole('button', { name: '移除末尾空白日', exact: true })).toHaveCount(0)
})
