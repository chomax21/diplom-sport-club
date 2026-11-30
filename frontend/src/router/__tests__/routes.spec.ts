import { describe, expect, it } from 'vitest'

import router from '../index'

describe('router', () => {
  it('redirects the root to the dashboard and keeps demo routes out', () => {
    const root = router.getRoutes().find((route) => route.path === '/')

    expect(root?.redirect).toEqual({ name: 'dashboard' })
    expect(router.hasRoute('landing')).toBe(false)
    expect(router.hasRoute('ui-kit')).toBe(false)
  })
})
