import json, os, pathlib, sys
from playwright.sync_api import sync_playwright, expect
base=os.environ.get('E2E_BASE_URL','http://127.0.0.1:8791')
out=pathlib.Path('.wrangler/qa'); out.mkdir(parents=True,exist_ok=True)

def check_stale_study_tabs(browser):
    context = browser.new_context()
    first, other = context.new_page(), context.new_page()
    errors = []
    for tab in (first, other):
        tab.on('pageerror', lambda error: errors.append(str(error)))

    def open_study(tab):
        tab.goto(base + '/my-study/', wait_until='domcontentloaded')
        expect(tab.locator('html')).to_have_attribute('data-catalog-ready', 'true')

    def import_tasks(ids, filename):
        plan = {'favorites': ['anki'], 'tasks': [
            {'id': id_, 'title': id_.upper(), 'minutes': 30, 'done': False} for id_ in ids]}
        first.locator('#import-plan').set_input_files({
            'name': filename, 'mimeType': 'application/json', 'buffer': json.dumps(plan).encode()})
        expect(first.locator('#task-list .task')).to_have_count(len(ids))
        open_study(other)

    def remove(tab, title, occurrence=0):
        row = tab.locator('#task-list .task').filter(has_text=title).nth(occurrence)
        row.get_by_role('button', name='移除').click()

    def stored_tasks():
        plan = first.evaluate("JSON.parse(localStorage.getItem('deutsch-hub.study.v1'))")
        return [(task['id'], task['done']) for task in plan['tasks']]

    open_study(first)
    import_tasks(['alpha', 'beta', 'gamma'], 'tasks.json')
    remove(other, 'ALPHA')
    first.locator('#goal-hours').fill('7')
    first.get_by_role('checkbox', name='完成 BETA').click()
    assert stored_tasks() == [('beta', True), ('gamma', False)]
    expect(first.locator('#goal-hours')).to_have_value('7')

    # The other tab deletes BETA. An old Remove button cannot remove its neighbor.
    remove(other, 'BETA')
    remove(first, 'BETA')
    assert stored_tasks() == [('gamma', False)]
    expect(first.locator('#task-count')).to_have_text('0 / 1 完成')
    expect(first.locator('#plan-note')).to_contain_text('列表已刷新')

    # Explicit removal must remain removal even when another tab already removed it.
    other.get_by_role('button', name='取消收藏').click()
    first.get_by_role('button', name='取消收藏').click()
    expect(first.locator('#favorite-count')).to_have_text('0 个')
    expect(first.locator('#goal-hours')).to_have_value('7')

    # Legacy backups allow duplicate rows: decline an ambiguous stale edit,
    # then allow the user to remove the remaining row from the refreshed view.
    import_tasks(['dup', 'dup', 'gamma'], 'duplicates.json')
    remove(other, 'DUP')
    remove(first, 'DUP', 1)
    assert stored_tasks() == [('dup', False), ('gamma', False)]
    expect(first.locator('#plan-note')).to_contain_text('列表已刷新')
    remove(first, 'DUP')
    assert stored_tasks() == [('gamma', False)]
    assert not errors, errors
    context.close()

with sync_playwright() as p:
    browser=p.chromium.launch(channel=os.environ.get('E2E_BROWSER_CHANNEL','msedge'),headless=True)
    context=browser.new_context(viewport={'width':1440,'height':1000})
    page=context.new_page()
    errors=[]
    page.on('pageerror',lambda error:errors.append(str(error)))
    def go(route):
        page.goto(base+route,wait_until='domcontentloaded')
        page.wait_for_function("document.documentElement.dataset.catalogReady === 'true'")
    go('/')
    expect(page.locator('main h1')).to_be_visible()
    expect(page.locator('[data-resource-count]')).to_have_text('128')
    assert page.locator('.category-tile').count()==12
    assert page.locator('.study-loop li').count()==5
    assert page.locator('.level-stop').count()==5
    page.screenshot(path=str(out/'desktop-home.png'))
    go('/study/')
    assert page.locator('.level-row').count()==5
    assert page.locator('.skill-item').count()==4
    expect(page.locator('.review-clock')).to_contain_text('间隔单位：天')
    go('/study/b1-week/')
    assert page.locator('.day-row').count()==7
    expect(page.locator('.week-facts')).to_contain_text('3 小时 55 分钟')
    assert page.locator('.day-output strong').count()==7
    go('/resources/?category=grammar&level=B1')
    assert page.locator('.live-card').count()>0
    assert all('语法与练习' in value for value in page.locator('.live-card .card-top').all_text_contents())
    page.locator('input[name=q]').fill('DW B1')
    page.locator('select[name=category]').select_option('')
    page.get_by_role('button',name='应用筛选').click()
    expect(page.locator('.live-card')).to_have_count(2)
    expect(page.locator('.live-card h3').filter(has_text='Nicos')).to_have_count(1)
    page.reload(wait_until='domcontentloaded')
    expect(page.locator('input[name=q]')).to_have_value('DW B1')
    go('/resources/?q=NONEXISTENT12345')
    expect(page.get_by_role('status').filter(has_text='没有匹配资源')).to_be_visible()
    go('/resources/')
    expect(page.locator('.live-card')).to_have_count(24)
    page.locator('.catalog-pager a',has_text='2').click()
    assert 'page=2' in page.url
    assert page.locator('.live-card').count()==24
    go('/resource/anki/')
    expect(page.locator('main h1')).to_contain_text('Anki')
    page.get_by_role('button',name='收藏资源').click()
    page.get_by_role('button',name='加入本周计划').click()
    go('/my-study/')
    expect(page.locator('#favorite-count')).to_have_text('1 个')
    expect(page.locator('#task-count')).to_have_text('0 / 1 完成')
    page.locator('#task-list input[type=checkbox]').check()
    expect(page.locator('#task-count')).to_have_text('1 / 1 完成')
    page.locator('#goal-level').select_option('B1')
    page.locator('#goal-hours').fill('5')
    page.get_by_role('button',name='保存目标').click()
    page.reload(wait_until='domcontentloaded')
    expect(page.locator('#goal-level')).to_have_value('B1')
    before=page.evaluate("localStorage.getItem('deutsch-hub.study.v1')")
    page.locator('#import-plan').set_input_files({'name':'invalid.json','mimeType':'application/json','buffer':json.dumps({'favorites':[],'tasks':[{'id':'x','title':'x','minutes':30,'done':'yes'}]}).encode()})
    expect(page.locator('#plan-note')).to_contain_text('原计划未改变')
    assert page.evaluate("localStorage.getItem('deutsch-hub.study.v1')")==before
    with page.expect_download() as download_info:page.get_by_role('button',name='导出学习计划').click()
    exported=download_info.value
    exported.save_as(str(out/'study-plan.json'))
    assert json.loads((out/'study-plan.json').read_text(encoding='utf-8'))['tasks'][0]['done'] is True
    # A slow catalog must not block local tasks or reset an unsaved goal.
    catalog_routes = []
    page.route('**/api/public-catalog', lambda route: catalog_routes.append(route))
    with page.expect_request('**/api/public-catalog'):
        page.goto(base+'/my-study/', wait_until='domcontentloaded')
    expect(page.locator('#task-list input')).to_be_checked()
    page.locator('#goal-hours').fill('7')
    assert len(catalog_routes) == 1
    catalog_routes.pop().continue_()
    expect(page.locator('#favorite-list a')).to_have_attribute('href', '/resource/anki/')
    expect(page.locator('#goal-hours')).to_have_value('7')
    page.unroute('**/api/public-catalog')
    # A failed catalog must still allow loading, editing and exporting local data.
    page.route('**/api/public-catalog', lambda route: route.fulfill(status=503, body='{}'))
    page.goto(base+'/my-study/', wait_until='domcontentloaded')
    expect(page.locator('.catalog-error')).to_contain_text('本机学习计划')
    expect(page.locator('#favorite-count')).to_have_text('1 个')
    expect(page.locator('#favorite-list')).to_contain_text('anki')
    page.locator('#task-list input').uncheck()
    expect(page.locator('#task-count')).to_have_text('0 / 1 完成')
    with page.expect_download() as local_export:
        page.get_by_role('button', name='导出学习计划').click()
    local_export.value.save_as(str(out/'study-plan-offline.json'))
    assert json.loads((out/'study-plan-offline.json').read_text(encoding='utf-8'))['tasks'][0]['done'] is False
    page.unroute('**/api/public-catalog')
    # A statistics-only outage is unrelated to the catalog or the local plan.
    page.route('**/api/stats', lambda route: route.abort())
    with page.expect_event('requestfailed', predicate=lambda req: req.url.endswith('/api/stats')):
        go('/my-study/')
    expect(page.locator('#favorite-list a')).to_have_attribute('href', '/resource/anki/')
    expect(page.locator('.catalog-error')).to_have_count(0)
    page.unroute('**/api/stats')
    check_stale_study_tabs(browser)
    go('/admin/')
    expect(page.locator('#admin-status')).to_contain_text('管理员验证未通过')
    expect(page.locator('#admin-editor')).not_to_be_visible()
    for route in ['/','/study/','/study/b1-week/','/resources/','/resource/anki/','/my-study/','/news/','/exams/','/levels/b1/']:
        for width,height in [(390,844),(768,1024),(1440,1000)]:
            page.set_viewport_size({'width':width,'height':height})
            go(route)
            assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'),route+' horizontal overflow at '+str(width)
    page.screenshot(path=str(out/'mobile-b1.png'),full_page=True)
    assert not errors,errors
    browser.close()
print(json.dumps({'passed':True,'flows':['首页学习闭环图','A1-C1 学习路线图','四技能入口','主动回忆与间隔复习说明','B1 七日计划和成果标准','组合筛选','刷新保持','空结果','分页','收藏','计划','打卡','目标保存','错误导入保留原数据','备份导出','目录延迟不重置目标','目录故障仍可读写和导出本地计划','统计故障不误报目录中断','跨标签页任务勾选和移除','重复任务的过期操作不误删','跨标签页取消收藏不回弹','更新列表保留未保存目标','管理员拒绝','9页手机/平板/桌面无横向溢出'],'pageErrors':errors},ensure_ascii=False))

