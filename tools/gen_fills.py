"""生成 words.xml / rewards.xml 的补译表。

words：382 个词在官方库里都有，只是「一英文多中文」被保守策略跳过了。
       取最高频候选自动填充，个别明显不妥的手工覆盖。
rewards：按奖励 ID 查官方 UI_{ID}_NAME；查不到的按语义人工指定。
"""
import json, re, os, zipfile, collections

WORK = os.path.dirname(os.path.abspath(__file__))
CNJAR = r'E:\a修改器\NMSSaveEditor\NMSSaveEditor-CN.jar'
CJK = re.compile(r'[\u3000-\u9fff]')

en = json.load(open(os.path.join(WORK, 'official_en.json'), encoding='utf-8'))
cn = json.load(open(os.path.join(WORK, 'official_cn.json'), encoding='utf-8'))

exact = collections.defaultdict(collections.Counter)
for k, e in en.items():
    c = cn.get(k)
    if e and c:
        exact[e.strip()][c.strip()] += 1

# 自动填充里明显不妥的，手工指定
WORD_FIX = {
    'has': '有', 'lies': '谎言', 'communion': '交流', 'imperfect': '不完美',
    'death': '死亡', 'does': '做', 'while': '当', 'yet': '然而',
    'beyond': '彼方', 'shall': '将', 'their': '他们的', 'calling': '呼唤',
}

z = zipfile.ZipFile(CNJAR)
wx = z.read('nomanssave/db/words.xml').decode('utf-8')
miss_w = [v for v in re.findall(r'text="([^"]*)"', wx) if v and not CJK.search(v)]

words = {}
for w in miss_w:
    if w in WORD_FIX:
        words[w] = WORD_FIX[w]
    elif exact.get(w):
        words[w] = exact[w].most_common(1)[0][0]
    else:
        words[w] = None

# 奖励名：先按 ID 查官方 UI_{ID}_NAME，查不到的手工指定
REWARD_FIX = {
    '^EXPED_BUG_ARMOR': '几丁质外骨骼',
    '^EXPED_BUG_GLOVE': '几丁质护手',
    '^EXPD_SHIPMAT13': '隐蔽涂装',
    '^BLD_SHIPBREAK2': '无法回收的残骸',
    '^BLD_SHIPBREAK4': '受损的飞船',
    '^EXPD_PETCUST11': '机械爪',
    '^S10_PART1A': '构造体头部：亚特拉迪姆',
    '^S10_PART1B': '构造体头部：绯红',
    '^S10_PART2': '构造体手部',
    '^S10_PART3': '构造体躯干',
    '^S10_PART4': '构造体足部',
    '^S10_PART5': '构造体腿部',
    '^JETS_CORRUPT': '不谐尾迹',
    '^EXPD_BANNER09': '乌托邦远征旗帜',
    '^EXPD_SPEC02': 'SSV Normandy SR1',
    '^TWITCH_391': '孵化兜帽',
    '^TWITCH_392': '机械爪',
    '^TWITCH_334': '几何披风',
    '^TWITCH_071': '动作追踪器',
    '^TWITCH_029': '机器同伴',
}

rx = z.read('nomanssave/db/rewards.xml').decode('utf-8')
rows = re.findall(r'<(\w+) id="([^"]*)" name="([^"]*)"', rx)
rewards = {}
for _t, rid, rname in rows:
    if not rname or CJK.search(rname):
        continue
    if rid in REWARD_FIX:
        rewards[rid] = REWARD_FIX[rid]
        continue
    key = rid.lstrip('^')
    got = None
    for cand in (f'UI_{key}_NAME', f'{key}_NAME'):
        v = cn.get(cand)
        if v and not re.search(r'<[A-Z_]+>|。\n', v):
            got = v
            break
    rewards[rid] = got

json.dump({'words': words}, open(os.path.join(WORK, 'words_fill.json'), 'w',
                                 encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump({'rewards': rewards}, open(os.path.join(WORK, 'rewards_fill.json'), 'w',
                                     encoding='utf-8'), ensure_ascii=False, indent=1)

nb = [w for w, v in words.items() if v is None]
print(f'words: {len(words)} 条，其中未定 {len(nb)} 条 {nb[:10]}')
nr = [k for k, v in rewards.items() if v is None]
print(f'rewards: {len(rewards)} 条，其中未定 {len(nr)} 条')
for k, v in rewards.items():
    print(f'   {k:24s} -> {v}')
