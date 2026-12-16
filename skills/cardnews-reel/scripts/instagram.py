"""Instagram browser UI helpers. No credentials or default account."""
import re
import time

N = {
    'create': r'^(Create(?: Create)?|New post|새로운 게시물(?: 만들기)?|만들기)$',
    'post': r'^(Post(?: Post)?|게시물(?: 게시물)?)$',
    'select': r'^(Select from computer|컴퓨터에서 선택)$',
    'next': r'^(Next|다음)$',
    'share': r'^(Share|공유하기)$',
    'ai': r'^(Add AI label|AI 레이블 추가)$',
    'success': r'(Your reel has been shared|Your post has been shared|릴스가 공유되었습니다|게시물이 공유되었습니다)',
    'published_ai': r'^(AI info|AI content|AI 콘텐츠|AI 정보)$',
}


class Stop(Exception):
    pass


def normal(text):
    return ' '.join((text or '').split())


def visible(loc):
    return [loc.nth(i) for i in range(loc.count()) if loc.nth(i).is_visible()]


def one(loc, purpose):
    items = visible(loc)
    if len(items) != 1:
        raise Stop(f'{purpose}: expected one visible element, found {len(items)}')
    return items[0]


def button(page, key):
    return one(page.get_by_role('button', name=re.compile(N[key], re.I)), key)


def ai_switch(page):
    label = one(page.get_by_text(re.compile(N['ai'], re.I), exact=True), 'AI label')
    # Find the nearest small semantic group containing this label and one switch.
    for depth in range(1, 5):
        group = label.locator('/'.join(['..'] * depth))
        items = visible(group.locator('[role="switch"], input[type="checkbox"]'))
        if len(items) == 1:
            return items[0]
        if len(items) > 1:
            break
    raise Stop('Cannot identify AI switch unambiguously; publishing blocked')


def checked(switch):
    aria = switch.get_attribute('aria-checked')
    if aria in ('true', 'false'):
        return aria == 'true'
    if switch.evaluate('(e) => e.tagName === "INPUT" && e.type === "checkbox"'):
        return switch.is_checked()
    raise Stop('AI switch has no readable checked state; publishing blocked')


def enable_ai(page):
    s = ai_switch(page)
    if not checked(s):
        s.click()
    if not checked(ai_switch(page)):
        raise Stop('AI label did not turn on; publishing blocked')


def verify_account(page, account):
    page.goto(f'https://www.instagram.com/{account}/', wait_until='domcontentloaded')
    try:
        name = re.compile(r'^(Edit profile|프로필 편집)$', re.I)
        page.get_by_role('link', name=name).or_(page.get_by_role('button', name=name)).first.wait_for(timeout=20000)
    except Exception:
        raise Stop(f'Login as {account} in the dedicated browser first; account was not verified')
    # Own-profile edit action is absent on another account's public profile.
    if page.url.rstrip('/').split('/')[-1].lower() != account.lower():
        raise Stop('Unexpected account/profile URL')


def compose(page, p):
    create = page.get_by_role('link', name=re.compile(N['create'], re.I))
    one(create, 'Create').click()
    menu = visible(page.get_by_role('link', name=re.compile(N['post'], re.I)))
    if menu:
        if len(menu) != 1:
            raise Stop('Ambiguous Post menu')
        menu[0].click()
    select = page.get_by_role('button', name=re.compile(N['select'], re.I))
    select.wait_for(timeout=15000)
    with page.expect_file_chooser() as chooser:
        one(select, 'Select file').click()
    chooser.value.set_files(p['images'] if p.get('kind')=='carousel' else p['video'])
    page.get_by_role('button', name=re.compile(N['next'], re.I)).wait_for(timeout=30000)
    crop = visible(page.get_by_role('button', name=re.compile(r'^(Select crop|자르기 선택)$', re.I)))
    if not crop:
        raise Stop('Crop chooser unavailable; cannot verify 9:16')
    # Instagram nests two identically named buttons; the inner button is interactive.
    crop[-1].click()
    if p.get('kind')=='carousel':
        ratio=page.get_by_role('button',name=re.compile(r'^(Original|원본)(?:\s|$)',re.I))
        one(ratio,'Original card ratio').click()
    else:
        ratio = page.get_by_role('button', name=re.compile(r'^9:16(?:\s|$)'))
        one(ratio, '9:16 ratio').click()
    button(page,'next').click()
    if p.get('kind')!='carousel':
        page.get_by_text(re.compile(r'^(Cover photo|커버 사진)$',re.I),exact=True).wait_for(timeout=30000)
    button(page,'next').click()
    page.get_by_text(re.compile(N['ai'], re.I), exact=True).wait_for(timeout=15000)
    boxes = page.locator('[contenteditable="true"][role="textbox"], textarea[placeholder="Write a caption..."], textarea[placeholder="캡션 추가..."]')
    box = one(boxes, 'caption')
    box.fill(p['caption'])
    # Move focus without Escape (Escape closes Instagram's composer).
    # Hashtag autocomplete covers the AI row. Dismiss it via the composer heading,
    # outside its bounds, without Escape (which would close the composer).
    heading=r'^(New post|Create new post|새 게시물|새 게시물 만들기)$' if p.get('kind')=='carousel' else r'^(New reel|새 릴스)$'
    one(page.get_by_role('heading', name=re.compile(heading,re.I)), 'Post format heading').click()
    if normal(box.inner_text() if box.get_attribute('contenteditable') == 'true' else box.input_value()) != normal(p['caption']):
        raise Stop('Caption mismatch; publishing blocked')
    enable_ai(page)


def find_post(page, account, caption, timeout=90000):
    # Grid alt text is often an image description, not the post caption.
    needle = normal(caption)
    deadline = time.monotonic() + timeout / 1000
    visited = set()
    while time.monotonic() < deadline:
        page.goto(f'https://www.instagram.com/{account}/', wait_until='domcontentloaded')
        page.locator('a[href*="/reel/"], a[href*="/p/"]').first.wait_for(timeout=15000)
        # Keep links as the grid scrolls: Instagram may unmount earlier rows.
        grid = {}
        for _ in range(2):
            links=page.locator('a[href*="/reel/"], a[href*="/p/"]')
            before=len(grid)
            for a in links.all():
                href=a.get_attribute('href')
                if not re.fullmatch(r'/(?:[^/]+/)?(?:reel|p)/[A-Za-z0-9_-]+/?',href or ''):continue
                grid['https://www.instagram.com'+href]=True
            if len(grid)==before:break
            links.last.scroll_into_view_if_needed()
            page.wait_for_timeout(1000)
        candidates = list(grid)
        # Inspect actual public post captions; never infer publication from a thumbnail.
        for url in candidates[:12]:
            if url in visited:continue
            visited.add(url)
            page.goto(url, wait_until='domcontentloaded')
            scope = page.locator('article').first
            if not scope.count():scope = page.get_by_role('main').first
            try:
                scope.get_by_text(caption, exact=True).first.wait_for(timeout=2500)
            except Exception:
                continue
            if needle in normal(scope.inner_text()):return url
        page.wait_for_timeout(3000)
    raise Stop('Published permalink could not be matched; do not retry publication')


def verify_public_ai(page, url):
    page.goto(url, wait_until='domcontentloaded')
    try:
        pattern = re.compile(N['published_ai'], re.I)
        page.get_by_role('button', name=pattern).or_(page.get_by_text(pattern, exact=True)).first.wait_for(timeout=20000)
    except Exception:
        raise Stop('Published AI label could not be verified; remaining queue stopped')
