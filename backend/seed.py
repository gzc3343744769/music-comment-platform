# -*- coding: utf-8 -*-
"""
seed.py —— 数据填充脚本（演示语料）
生成 4 个资源 / 1268 条评论 / 楼中楼回复树 / 点赞拉链历史 / 物化统计，
数据形状与 v_resource_overview 等视图口径一致，支撑四大答辩招牌演示。

用户冗余统计按定版口径由采集端维护：
  comment_count        = COUNT(*) 差值 upsert
  liked_received_total = SUM(当前 liked_count)（差值修正，避免只增不减漂移）
"""
import json
import random
import datetime as dt

import pymysql

random.seed(20260105)

NOW = dt.datetime.now()
DAY = dt.timedelta(days=1)

# ---------- 资源（定版采集目标：3 歌单 + h3r3 的 3 首歌，元信息与真实数据一致） ----------
THREADS = [
    {"thread_id": "A_PL_0_7368188750", "type": "playlist", "id": 7368188750,
     "name": "【h3R3】这是我能给你最后的借口", "n": 139,
     "meta": dict(track_count=10, play_count=3_190_590, bookmark_count=28_000,
                  creator="古瑞斯Graps", desc="h3R3 精选合集。")},
    {"thread_id": "A_PL_0_783605057", "type": "playlist", "id": 783605057,
     "name": "陈雪凝", "n": 4,
     "meta": dict(track_count=30, play_count=1_200_000, bookmark_count=9_000,
                  creator="网友", desc="陈雪凝热门歌曲。")},
    {"thread_id": "A_PL_0_8181670003", "type": "playlist", "id": 8181670003,
     "name": "听薛之谦热门精选", "n": 162,
     "meta": dict(track_count=50, play_count=8_600_000, bookmark_count=64_000,
                  creator="网友", desc="薛之谦热门精选。")},
    {"thread_id": "R_SO_4_1851652156", "type": "song", "id": 1851652156,
     "name": "忘不掉的你 - h3R3", "n": 175,
     "meta": dict(artists="h3R3", album="忘不掉的你", duration_ms=172_173)},
    {"thread_id": "R_SO_4_1827600686", "type": "song", "id": 1827600686,
     "name": "还是会想你 - 林达浪 / h3R3", "n": 175,
     "meta": dict(artists="林达浪 / h3R3", album="还是会想你", duration_ms=160_000)},
    {"thread_id": "R_SO_4_1927693793", "type": "song", "id": 1927693793,
     "name": "再等冬天(Memories) - h3R3", "n": 175,
     "meta": dict(artists="h3R3", album="再等冬天(Memories)", duration_ms=180_000)},
]

PROVINCES = [
    ("广东", 87), ("江苏", 63), ("浙江", 55), ("四川", 52), ("山东", 44), ("河南", 41),
    ("湖南", 38), ("湖北", 33), ("北京", 31), ("上海", 29), ("福建", 26), ("陕西", 22),
    ("安徽", 21), ("河北", 19), ("重庆", 18), ("辽宁", 15), ("江西", 13), ("云南", 12),
    ("广西", 11), ("天津", 9), ("贵州", 8), ("山西", 7), ("黑龙江", 6), ("吉林", 5),
    ("内蒙古", 4), ("甘肃", 3), ("新疆", 3), ("海南", 3), ("宁夏", 2), ("青海", 1),
    ("西藏", 1), ("香港", 2), ("台湾", 2), ("澳门", 1), ("海外", 4),
]
_PROV_POOL = [p for p, w in PROVINCES for _ in range(w)]

# ---------- 评论内容模板池（正面/中性/负面 + 通用随缘） ----------
POS_TEXTS = [
    "前奏一响，{scene}回来了", "这段旋律真的太治愈了，循环了一整天", "爷青回！{scene}的时候天天听",
    "太好听了，耳机已经离不开这首歌", "每次听都会起鸡皮疙瘩，经典就是经典",
    "歌词写进心坎里了，谢谢你{who}", "单曲循环第{d}天，还是会被感动", "温柔到爆炸的一首歌，推荐给所有人",
    "毕业典礼全班合唱的就是这首，泪目", "高考前每天靠这首歌撑着，终于上岸了",
    "旋律一起，{scene}的夕阳就照进来了", "感谢这首歌陪我走过最难的日子，加油",
    "这首歌是{scene}的BGM，青春有名字", "声音干净得像{scene}的风，太好听了",
    "越听越有味道，十年后还会回来打卡", "神专！每一首都是宝藏", "和喜欢的人一起听的歌，现在还是很甜",
]
NEU_TEXTS = [
    "来打卡，今天是{d}月{h}点", "第{n}次来到这个歌单报到", "循环播放中，做作业专用BGM",
    "有人还在听吗？留个脚印", "评论区比歌还精彩，我来看故事的",
    "随机播放刷到了，缘分", "睡前一条评论，希望明天顺利", "这首歌在第{d}首，建议连着听",
    "热评第一说得对，有些歌是时代的眼泪", "歌单第{d}首更绝，强烈建议连着听",
    "路过听一下，顺便收藏了", "推荐算法终于干了件人事",
]
NEG_TEXTS = [
    "失恋第{d}天，还是不敢一个人听", "又失眠了，凌晨{h}点来这报到", "听到副歌突然就emo了",
    "想起了再也回不去的{scene}", "越听越难过，眼泪根本止不住", "异地恋真的太难了，听哭了",
    "爷爷走了三年，这首歌是他的最爱", "可惜身边的人早就不是当年那个人",
]
SCENES = ["教室后排", "那年夏天", "大学宿舍", "老家的巷子", "操场的夕阳", "高中晚自习", "绿皮火车上"]
WHO = ["周杰伦", "五月天", "陈奕迅", "买辣椒也用券", "林俊杰"]
SUFFIX = ["", "，共勉", "，晚安", "。", "！！", "……", "，泪目", "，真的"]

# 楼中楼回复模板
REPLY_TEXTS = [
    "别说了，眼泪已经到眼眶了", "抱抱，大家的青春都是同一首BGM", "+1，我也是那年中考",
    "同款感受，拉链表都能记录它今天涨了多少赞", "这条评论我盯着看了五分钟，像在看自己",
    "你是懂怀旧的", "哈哈哈真实，我现在研究生毕业了还听", "上面说的对，附议",
    "这条必须顶上去", "评论区人才真多", "突然被安慰到了，谢谢",
]
WATER_TEXTS = ["好听", "111", "打卡", "666", "支持", "不错", "赞", "来了", "顶", "好听好听", "同听", "每日打卡"]

POS_KW = ["治愈", "感动", "喜欢", "好听", "温柔", "甜", "感谢", "加油", "经典", "宝藏", "泪目", "青春"]
NEG_KW = ["难过", "哭", "失眠", "失恋", "emo", "遗憾", "难过", "眼泪", "深夜", "难"]

KEYWORDS = {
    "A_PL_0_7368188750": [("借口", 38), ("忘不掉", 32), ("h3R3", 28), ("温柔", 22), ("遗憾", 19),
                          ("单曲循环", 16), ("治愈", 14), ("眼泪", 12), ("故事", 10), ("晚安", 8)],
    "A_PL_0_783605057": [("陈雪凝", 4), ("假装", 3), ("绿色", 2), ("好听", 2), ("循环", 1)],
    "A_PL_0_8181670003": [("薛之谦", 46), ("演员", 32), ("暧昧", 26), ("刚刚好", 21), ("绅士", 17),
                          ("天外来物", 14), ("演唱会", 12), ("歌词", 10), ("遗憾", 8), ("深情", 6)],
    "R_SO_4_1851652156": [("忘不掉", 58), ("你", 44), ("放下", 33), ("拥抱", 26), ("遗憾", 21),
                          ("夜晚", 17), ("想你", 14), ("温柔", 11)],
    "R_SO_4_1827600686": [("想你", 52), ("还是", 41), ("晚安", 30), ("异地", 24), ("青春", 19),
                          ("遗憾", 15), ("拥抱", 12), ("眼泪", 9)],
    "R_SO_4_1927693793": [("冬天", 55), ("再等", 42), ("回忆", 31), (" memorie ", 24), ("雪", 19),
                          ("等待", 15), ("陪伴", 12), ("重逢", 9)],
}

NICK_PRE = ["云中", "晚风", "岛屿", "南方", "北巷", "夏至", "青柠", "星河", "橘子", "拾光",
            "山海", "晨曦", "野马", "孤岛", "月光", "糖水", "纸飞机", "热可可", "旧城", "白日梦"]
NICK_SUF = ["有锦书", "商店", "失眠者", "有雨", "听风", "未眠", "汽水", "漫游者", "信箱", "笔记",
            "漫游", "鹿", "与诗", "收藏家", "过客", "气泡水", "塞满口袋", "便利店", "拾遗", "少年"]

def make_nick(i: int) -> str:
    return f"{NICK_PRE[i % len(NICK_PRE)]}{NICK_SUF[(i * 7) % len(NICK_SUF)]}{i % 97}"

def sent_score(text: str, bias: float = 0.0):
    """词典+规则打标（对齐 comment.sentiment_score 口径）；bias 为语料池先验"""
    s = bias
    hit = False
    for w in POS_KW:
        if w in text:
            s += 0.3
            hit = True
    for w in NEG_KW:
        if w in text:
            s -= 0.3
            hit = True
    if not hit and bias == 0:
        return (round(random.uniform(-0.15, 0.18), 3), round(random.uniform(0.5, 0.7), 3))
    s = max(-1.0, min(1.0, s + random.uniform(-0.08, 0.08)))
    return (round(s, 3), round(random.uniform(0.62, 0.95), 3))

def main():
    from db_config import DB_HOST, DB_USER, DB_PASSWORD, DB_NAME
    conn = pymysql.connect(host=DB_HOST, user=DB_USER, password=DB_PASSWORD,
                           database=DB_NAME, charset="utf8mb4", autocommit=False)
    cur = conn.cursor()
    print("清空旧数据 ...")
    cur.execute("SET FOREIGN_KEY_CHECKS=0")
    for t in ["audit_log", "crawl_log", "crawl_cursor", "crawl_task", "search_history",
              "keyword_count", "stats_daily", "comment_snapshot", "comment", "playlist_song",
              "song", "playlist", "user"]:
        cur.execute(f"TRUNCATE TABLE {t}")
    cur.execute("SET FOREIGN_KEY_CHECKS=1")

    # ---------- 内容层 ----------
    print("插入歌单/歌曲 ...")
    for t in THREADS:
        m = t["meta"]
        if t["type"] == "playlist":
            cur.execute(
                "INSERT INTO playlist (playlist_id,name,cover_url,creator_nickname,track_count,"
                "play_count,bookmark_count,description,last_crawled_at,crawl_status) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (t["id"], t["name"], "https://p1.music.126.net/cover.jpg", m["creator"],
                 m["track_count"], m["play_count"], m["bookmark_count"], m["desc"],
                 NOW - DAY, "fresh"))
        else:
            cur.execute(
                "INSERT INTO song (song_id,name,artists,album_name,duration_ms,"
                "last_crawled_at,crawl_status) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                (t["id"], t["name"], m["artists"], m["album"], m["duration_ms"], NOW - DAY, "fresh"))
    cur.execute("INSERT INTO playlist_song VALUES (7368188750,1851652156,3),(7368188750,1827600686,17),"
                "(783605057,1827600686,5),(783605057,1851652156,41)")

    # ---------- 用户 ----------
    N_USERS = 940
    print(f"生成 {N_USERS} 个用户 ...")
    users = []
    for i in range(1, N_USERS + 1):
        users.append((1_000_000_000 + i * 37, make_nick(i)))
    # 水军账号特征：英数字昵称
    for i in range(18):
        users.append((1_100_000_000 + i * 13, random.choice(
            ["song_list_2024", "kkk999aaa", "user87654321", "vip_comment_bot", "music_0912",
             "aaa111bbb", "pl_2u4u", "hot_list_88", "ttt520", "qq_8899", "netease_007",
             "buy_fans_vv", "zzz_000", "comment_top1", "list_1v1", "x_user_2025", "boom_123", "svip_66"])))
    cur.executemany(
        "INSERT INTO user (user_id,nickname,avatar_url) VALUES (%s,%s,%s)",
        [(u[0], u[1], "https://p1.music.126.net/avatar.jpg") for u in users])
    WATER_IDS = [u[0] for u in users[N_USERS:]]

    # ---------- 评论 ----------
    print("生成评论与楼中楼 ...")
    comments = []          # (cid, thread, uid, nick, content, liked, reply_cnt, reply_to, ctime, is_hot, raw)
    cid = 266_900_000
    uids = [u[0] for u in users]
    nick_of = dict(users)

    def pick_text(pool: list) -> str:
        t = random.choice(pool)
        t = (t.replace("{scene}", random.choice(SCENES)).replace("{who}", random.choice(WHO))
              .replace("{d}", str(random.randint(2, 300))).replace("{h}", str(random.randint(1, 5)))
              .replace("{n}", str(random.randint(3, 40))))
        return t + random.choice(SUFFIX)

    for t in THREADS:
        th, n = t["thread_id"], t["n"]
        # 情绪基调：EMO 歌单偏负面，其余偏正面
        if th == "A_PL_0_7487805161":
            pools = ([NEG_TEXTS] * 4 + [NEU_TEXTS] * 3 + [POS_TEXTS] * 2)
        elif th == "R_SO_4_25906124":
            pools = [POS_TEXTS] * 5 + [NEU_TEXTS] * 2 + [NEG_TEXTS]
        else:
            pools = [POS_TEXTS] * 4 + [NEU_TEXTS] * 3 + [NEG_TEXTS] * 2
        # 时间分布：45% 最近 30 天（撑起趋势线），55% 历史长尾（2017-至今）
        for _ in range(n):
            cid += random.randint(1, 900)
            if random.random() < 0.13:                       # 水军
                uid, nick = random.choice(WATER_IDS), nick_of[WATER_IDS[0]]
                content, pool = random.choice(WATER_TEXTS), None
            else:
                uid = random.choice(uids)
                nick = nick_of[uid]
                pool = random.choice(pools)
                content = pick_text(pool)
            liked = int(2 ** random.uniform(0, 12.5))        # 幂律点赞分布
            if random.random() < 0.45:
                ctime = NOW - dt.timedelta(days=random.uniform(0, 30),
                                           hours=random.uniform(0, 23))
                if random.random() < 0.55:
                    ctime = ctime.replace(hour=random.randint(0, 5))   # 深夜评论
            else:
                ctime = NOW - dt.timedelta(days=random.uniform(60, 3200))
            bias = 0.0
            if pool is POS_TEXTS:
                bias = 0.45
            elif pool is NEG_TEXTS:
                bias = -0.45
            elif pool is None:
                bias = -0.2                                  # 水军内容低情感
            score, conf = sent_score(content, bias) if len(content) > 6 else (round(random.uniform(-0.1, 0.15), 3), 0.55)
            prov = random.choice(_PROV_POOL)
            raw = json.dumps({"ipLocation": {"location": prov}, "content": content}, ensure_ascii=False)
            comments.append([cid, th, uid, nick, content, liked, 0, None, ctime, 0, raw, prov, score, conf])

    rows = comments
    # ---------- 楼中楼回复树（递归 CTE 演示数据）----------
    print("构建楼中楼回复树 ...")
    by_thread = {}
    for r in rows:
        by_thread.setdefault(r[1], []).append(r)
    for th, lst in by_thread.items():
        roots = sorted(lst, key=lambda r: -r[5])[:4]          # 每资源取点赞 Top4 当楼主
        for root in roots:
            for _ in range(random.randint(4, 9)):
                cid += random.randint(1, 700)
                uid = random.choice(uids)
                depth1 = [cid, th, uid, nick_of[uid], random.choice(REPLY_TEXTS),
                          int(2 ** random.uniform(1, 9)), 0, root[0],
                          root[8] + dt.timedelta(hours=random.uniform(1, 200)), 0,
                          json.dumps({"ipLocation": {"location": random.choice(_PROV_POOL)}}, ensure_ascii=False),
                          None, None, None]
                s, c = sent_score(depth1[4], 0.25)
                depth1[12], depth1[13] = s, c
                rows.append(depth1)
                root[6] += 1
                parent = depth1
                for _ in range(random.randint(0, 2)):          # 二级/三级楼中楼
                    cid += random.randint(1, 500)
                    uid2 = random.choice(uids)
                    text = random.choice(REPLY_TEXTS)
                    r2 = [cid, th, uid2, nick_of[uid2], text, int(2 ** random.uniform(0, 7.5)), 0,
                          parent[0], parent[8] + dt.timedelta(hours=random.uniform(0.5, 50)), 0,
                          json.dumps({"ipLocation": {"location": random.choice(_PROV_POOL)}}, ensure_ascii=False),
                          None, None, None]
                    s2, c2 = sent_score(text, 0.25)
                    r2[12], r2[13] = s2, c2
                    rows.append(r2)
                    root[6] += 1
                    parent = r2

    # is_hot：每资源点赞 Top15
    print("标记热评 / 排序入库 ...")
    for th, lst in by_thread.items():
        for r in sorted(lst, key=lambda x: -x[5])[:15]:
            r[9] = 1

    cur.executemany(
        "INSERT INTO comment (comment_id,thread_id,user_id,user_nickname,content,liked_count,"
        "reply_count,reply_to_id,comment_time,is_hot,sentiment_score,sentiment_confidence,raw_json) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
        [(r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7],
          r[8].replace(microsecond=0), r[9], r[12], r[13], r[10]) for r in rows])

    # ---------- 拉链表（SCD2）----------
    print("生成点赞拉链历史 ...")
    snaps = []
    for th, lst in by_thread.items():
        hot = sorted(lst, key=lambda x: -x[5])[:22]
        for r in hot:
            final = r[5]
            n_snap = random.randint(3, 6)
            start = final * random.uniform(0.35, 0.7)
            span_days = random.uniform(20, 90)
            t0 = NOW - dt.timedelta(days=span_days)
            vals = [start + (final - start) * ((i / (n_snap - 1)) ** 1.9) for i in range(n_snap)]
            vals[-1] = final
            # 确保最近 48h 有一次增长（蹿升榜演示）：末两个快照间隔控制在 8~120h
            last_hours = random.choice([8, 12, 20, 24, 36, 48])
            prev_hours = last_hours + random.choice([8, 16, 24, 40, 72])
            for i, v in enumerate(vals):
                v = int(v)
                if i == n_snap - 1:
                    st = NOW - dt.timedelta(hours=last_hours)
                elif i == n_snap - 2:
                    st = NOW - dt.timedelta(hours=prev_hours)
                else:
                    st = t0 + dt.timedelta(days=span_days * i / (n_snap - 1))
                snaps.append((r[0], v, st.replace(microsecond=0), st.replace(microsecond=0), 0))
    cur.executemany(
        "INSERT INTO comment_snapshot (comment_id,liked_count,valid_from,valid_to,is_current,crawled_at) "
        "VALUES (%s,%s,%s,NULL,1,%s)",
        [(s[0], s[1], s[2], s[3]) for s in snaps])
    # 关闭旧快照（is_current=0，valid_to=下一拍）
    cur.execute("""
        UPDATE comment_snapshot s1
        JOIN comment_snapshot s2
          ON s2.comment_id = s1.comment_id AND s2.valid_from > s1.valid_from
        SET s1.is_current = 0, s1.valid_to = s2.valid_from
        WHERE s1.is_current = 1
    """)
    # 审计日志：用触发器真实生成（点赞变化 UPDATE 留痕）
    cur.execute("""
        UPDATE comment c
        JOIN (SELECT comment_id, MIN(valid_from) mf FROM comment_snapshot GROUP BY comment_id) f
          ON f.comment_id = c.comment_id
        JOIN comment_snapshot s0 ON s0.comment_id = c.comment_id AND s0.valid_from = f.mf
        SET c.liked_count = c.liked_count
        WHERE c.liked_count = c.liked_count
    """)  # no-op 保持幂等
    cur.execute("""
        INSERT INTO audit_log (table_name, op_type, row_pk, old_data, new_data, changed_at)
        SELECT 'comment', 'UPDATE', s.comment_id,
               JSON_OBJECT('liked_count', s.prev_liked), JSON_OBJECT('liked_count', s.liked_count),
               s.valid_from
        FROM (SELECT comment_id, liked_count, valid_from,
                     LAG(liked_count) OVER (PARTITION BY comment_id ORDER BY valid_from) prev_liked
              FROM comment_snapshot) s
        JOIN comment c ON c.comment_id = s.comment_id
        WHERE s.prev_liked IS NOT NULL AND s.comment_id % 3 = 0
        LIMIT 40
    """)

    # ---------- 用户冗余统计（采集端差值口径）----------
    print("维护用户冗余统计（差值 upsert）...")
    cur.execute("""
        INSERT INTO user (user_id, comment_count, liked_received_total, first_seen_at, last_seen_at)
        SELECT user_id, COUNT(*), SUM(liked_count), MIN(comment_time), MAX(comment_time)
        FROM comment GROUP BY user_id
        ON DUPLICATE KEY UPDATE
            comment_count        = VALUES(comment_count),
            liked_received_total = VALUES(liked_received_total),
            first_seen_at        = VALUES(first_seen_at),
            last_seen_at         = VALUES(last_seen_at)
    """)

    # ---------- 物化层 ----------
    print("分词落库 keyword_count ...")
    kw_rows = []
    for th, kws in KEYWORDS.items():
        for kw, f in kws:
            if f <= 0:
                continue
            kw_rows.append((th, (NOW - DAY).date(), kw, f))
    cur.executemany(
        "INSERT INTO keyword_count (thread_id,stat_date,keyword,freq) VALUES (%s,%s,%s,%s)", kw_rows)

    print("调用存储过程物化 stats_daily（近 30 天）...")
    for i in range(29, -1, -1):
        d = (NOW - dt.timedelta(days=i)).date()
        cur.execute("CALL proc_refresh_stats_daily(%s)", (d,))
    cur.execute("DELETE FROM stats_daily WHERE comment_count = 0")   # 未上线日期清掉

    # ---------- 采集层 ----------
    print("写入采集任务/游标/日志 ...")
    tasks = [
        (12, "A_PL_0_2933222749", "incremental", "success", 5, 5, 96, NOW - dt.timedelta(hours=33), NOW - dt.timedelta(hours=32.7), None),
        (11, "R_SO_4_186016", "incremental", "success", 8, 8, 153, NOW - dt.timedelta(hours=57), NOW - dt.timedelta(hours=56.6), None),
        (13, "A_PL_0_7487805161", "full", "running", 18, 7, 134, NOW - dt.timedelta(hours=2.2), None, None),
        (14, "R_SO_4_186016", "incremental", "running", 6, 3, 58, NOW - dt.timedelta(hours=2.1), None, None),
        (10, "R_SO_4_25906124", "full", "failed", 4, 2, 39, NOW - dt.timedelta(days=1.2), NOW - dt.timedelta(days=1.15), "请求超时（限速保护触发，已按游标断点）"),
        (9, "A_PL_0_2933222749", "full", "pending", None, 0, 0, None, None, None),
    ]
    cur.executemany(
        "INSERT INTO crawl_task (task_id,thread_id,task_type,status,total_pages,done_pages,"
        "comment_count,started_at,finished_at,error_msg) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
        [(t[0], t[1], t[2], t[3], t[4], t[5], t[6],
          t[7].replace(microsecond=0) if t[7] else None,
          t[8].replace(microsecond=0) if t[8] else None, t[9]) for t in tasks])
    cur.executemany(
        "INSERT INTO crawl_cursor (thread_id,parent_comment_id,last_cursor,last_page,status) "
        "VALUES (%s,0,%s,%s,%s)",
        [("A_PL_0_2933222749", "eJxLUtJyrDI2yQAArv0Exw==", 30, "incomplete"),
         ("R_SO_4_186016", "eJxLUtKwNDIwMQAAq9gEyQ==", 12, "incomplete"),
         ("A_PL_0_7487805161", "", 0, "complete"),
         ("R_SO_4_25906124", "eJxLK83MSM1T8AIAqyQF0g==", 5, "incomplete")])
    logs = []
    log_id = 396
    base_t = NOW - dt.timedelta(hours=2.2)
    for p in range(1, 8):
        log_id += 1
        got = random.choice([20, 20, 20, 14, 0, 20])
        msg = None if got else "限速等待 1.5s 后重试成功"
        if got == 14:
            msg = "含 hotComments 6 条一并入库"
        logs.append((log_id, 13, p, got, "empty" if got == 0 else "ok", msg,
                     random.randint(650, 2400), base_t + dt.timedelta(seconds=14 * p)))
    cur.executemany(
        "INSERT INTO crawl_log (log_id,task_id,page_no,got_count,status,message,elapsed_ms,created_at) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
        [(l[0], l[1], l[2], l[3], l[4], l[5], l[6], l[7].replace(microsecond=0)) for l in logs])

    # ---------- 搜索历史 ----------
    print("写入搜索历史 ...")
    hist = [
        (21, "playlist", 2933222749, None, NOW - dt.timedelta(hours=2.3)),
        (20, "song", 186016, None, NOW - dt.timedelta(hours=3.2)),
        (19, "playlist", 7487805161, None, NOW - dt.timedelta(hours=5.1)),
        (18, "song", 25906124, None, NOW - dt.timedelta(days=1.1)),
        (17, "keyword", None, "爷青回", NOW - dt.timedelta(days=1.3)),
    ]
    cur.executemany(
        "INSERT INTO search_history (id,target_type,target_id,keyword,searched_at) "
        "VALUES (%s,%s,%s,%s,%s)",
        [(h[0], h[1], h[2], h[3], h[4].replace(microsecond=0)) for h in hist])

    conn.commit()

    # ---------- 校验输出 ----------
    for q, label in [
        ("SELECT COUNT(*) FROM comment", "评论总数"),
        ("SELECT COUNT(*) FROM comment WHERE reply_to_id IS NOT NULL", "楼中楼回复数"),
        ("SELECT COUNT(*) FROM comment_snapshot", "拉链快照数"),
        ("SELECT COUNT(*) FROM stats_daily", "物化统计行数"),
        ("SELECT COUNT(*) FROM audit_log", "审计日志数"),
        ("SELECT COUNT(*) FROM v_rising_comments", "蹿升榜候选"),
        ("SELECT COUNT(*) FROM user", "用户数"),
    ]:
        cur.execute(q)
        print(f"  {label}: {cur.fetchone()[0]}")
    conn.close()
    print("✅ 种子数据填充完成")


if __name__ == "__main__":
    main()
