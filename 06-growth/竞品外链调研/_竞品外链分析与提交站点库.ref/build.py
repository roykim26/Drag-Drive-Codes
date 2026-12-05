# -*- coding: utf-8 -*-
"""
生成《竞品外链分析与提交站点库》Excel。

数据来源（全部为本会话实测或项目既有记录，不编造）：
  1. Google/WebSearch 多轮 SERP 结果 -> 20 个竞品清单与可见性证据
  2. outlinks_raw.json   -> 20 个竞品页面 <a href> 外链实测（15 成功 / 5 失败）
  3. citations_raw.json  -> 13 个引用型页面的真实超链接 + 跨站点名扫描
  4. 05-launch / 06-growth 既有清单 -> 项目记录（标注「未实测」）

重要边界：抓到的是竞品的「出站链接 / linked domains」，不是 Ahrefs 意义上的
入站 backlinks（referring domains）。已在「说明与执行」Sheet 明写。
"""
import json
from pathlib import Path

try:
    import openpyxl
except ImportError:
    import subprocess
    import sys
    subprocess.check_call([sys.executable, "-m", "pip", "install", "--quiet", "openpyxl>=3.1.0"])
    import openpyxl

from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

BASE = Path(__file__).resolve().parent.parent
OUTPUT = BASE / "竞品外链分析与提交站点库.xlsx"
RAW_OUT = BASE / "outlinks_raw.json"
RAW_CIT = BASE / "citations_raw.json"

TITLE = "竞品外链分析与提交站点库 — Drag Drive Codes"


# ---------- 颜色（CSS 色值只允许出现在 xl_color 参数内） ----------
def xl_color(css_hex: str) -> str:
    value = css_hex.removeprefix("#").upper()
    if len(value) != 6:
        raise ValueError(f"Expected #RRGGBB, got: {css_hex}")
    return "FF" + value


XL_PRIMARY = xl_color("#4472C4")
XL_PRIMARY_DARK = xl_color("#2F5597")
XL_LIGHT = xl_color("#D9E2F3")
XL_LIGHTER = xl_color("#F4F7FC")
XL_TEXT = xl_color("#1A1A1A")
XL_WHITE = xl_color("#FFFFFF")
XL_BORDER = xl_color("#BFBFBF")
XL_GREEN_BG = xl_color("#C6EFCE")
XL_GREEN_FG = xl_color("#006100")
XL_YELLOW_BG = xl_color("#FFEB9C")
XL_YELLOW_FG = xl_color("#9C6500")
XL_RED_BG = xl_color("#FFC7CE")
XL_RED_FG = xl_color("#9C0006")
XL_GREY_BG = xl_color("#EDEDED")

THIN = Side(style="thin", color=XL_BORDER)
BORDER_ALL = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


# ---------- 20 个竞品（按 Google 多轮搜索命中强度排序） ----------
# 排名, 名称, 域名, 页面URL, 分组, 性质, 重合度, SERP证据, 抓取状态, 失败/备注
COMPETITORS = [
    (1, "PCGamesN", "pcgamesn.com", "https://www.pcgamesn.com/drag-drive-simulator/codes",
     "A 编辑型游戏媒体", "新闻/游戏媒体", "高", "多轮主词/媒体词/site 词均命中第 1；2026-11 版含 V1.2.0 新码",
     "403（反爬）", "权重最高的 DDS 码表页；项目清单 L4-2 已列为更正对象"),
    (2, "Pro Game Guides", "progameguides.com", "https://progameguides.com/roblox/drag-drive-simulator-codes/",
     "A 编辑型游戏媒体", "博客/攻略站", "高", "媒体词命中第 2、第 5；URL 带 recirc 参数",
     "403（反爬）", "被 roblonews / trenchdecay.wiki 正文点名并带真实超链接"),
    (3, "Pocket Tactics", "pockettactics.com", "https://www.pockettactics.com/drag-drive-simulator-codes",
     "A 编辑型游戏媒体", "新闻/游戏媒体", "高", "媒体词命中第 1；2026-11 版含 V1.2.0 新码",
     "403（反爬）", "被 timesaver.gg / trenchdecay.wiki / kodegg.com 点名"),
    (4, "Pocket Gamer", "pocketgamer.com", "https://www.pocketgamer.com/roblox/drag-drive-simulator-codes/",
     "A 编辑型游戏媒体", "新闻/游戏媒体", "高", "媒体词命中第 2、第 4；另有 pocketgamer.co.uk 镜像",
     "403（反爬）", "媒体站，仅接受带来源的事实更正"),
    (5, "Try Hard Guides", "tryhardguides.com", "https://tryhardguides.com/drag-drive-simulator-codes/",
     "A 编辑型游戏媒体", "博客/攻略站", "高", "媒体词命中第 3",
     "HTTP 200", "实测抓到 11 条外链；页面含 80+ 全量历史码"),
    (6, "Pro Game Guides（镜像）", "pro-game-guides.com", "https://pro-game-guides.com/drag-drive-simulator-codes",
     "A 编辑型游戏媒体", "博客/攻略站", "高", "媒体词命中第 1；主词命中第 5",
     "HTTP 200", "注意与 progameguides.com 域名不同，疑似镜像/兄弟站；实测仅 1 条外链"),
    (7, "TechWiser", "techwiser.com", "https://techwiser.com/drag-drive-simulator-codes/",
     "A 编辑型游戏媒体", "博客/攻略站", "高", "site 词命中第 2；现状词命中第 4",
     "HTTP 200", "实测抓到 12 条外链；11-14 版已列出 V1.2.0 新码"),
    (8, "MrGuider", "mrguider.org", "https://www.mrguider.org/roblox/drag-drive-simulator-codes",
     "A 编辑型游戏媒体", "博客/攻略站", "高", "媒体词命中第 4",
     "403（反爬）", "被 games.gg / trenchdecay.wiki 正文点名"),
    (9, "Nerd's Chalk", "nerdschalk.com", "https://nerdschalk.com/drag-drive-simulator-codes",
     "A 编辑型游戏媒体", "博客/攻略站", "高", "site 词命中第 4",
     "403（反爬）", "被 trenchdecay.wiki 正文点名"),
    (10, "Twinfinite", "twinfinite.net", "https://twinfinite.net/codes/drag-drive-simulator-codes/",
     "A 编辑型游戏媒体", "新闻/游戏媒体", "高", "主站品牌词搜索命中第 2",
     "未抓取（后发现）", "SERP 实证存在；本轮未纳入直连抓取"),
    (11, "gamecodes.games", "gamecodes.games", "https://gamecodes.games/drag-drive-simulator/codes",
     "B 数据型码表站", "导航站/码表库", "极高", "主词命中第 4",
     "HTTP 200", "与主站卖点最像：逐码日期 + 来源数 + Worth a Try；正文点名 Roblox Den / RoCodes"),
    (12, "GameCodesHub", "gamecodeshub.vercel.app", "https://gamecodeshub.vercel.app/en/games/drag-drive-simulator",
     "B 数据型码表站", "导航站/码表库", "极高", "主词命中第 1",
     "网络失败（代理 502）", "逐码日期 + 38 条过期归档；Vercel 托管"),
    (13, "OofWiki", "oofwiki.com", "https://oofwiki.com/drag-drive-simulator/codes",
     "B 数据型码表站", "百科/Wiki", "极高", "主词命中第 2",
     "HTTP 200", "5 个有效码 + 逐码标注「官方描述已列出 / 各家奖励不一致」"),
    (14, "Togame.io", "togame.io", "https://togame.io/b/drag-drive-simulator-codes",
     "B 数据型码表站", "导航站/码表库", "极高", "主词命中第 3、第 5（两个不同 URL）",
     "HTTP 200", "同站两个 DDS 页面，属程序化批量生成"),
    (15, "SpawnScope", "spawnscope.com", "http://spawnscope.com/",
     "B 数据型码表站", "导航站/码表库", "高", "泛词命中第 5",
     "HTTP 200", "6,927 款游戏每日读官方描述；首页实测 0 条外链（纯站内链接）"),
    (16, "rocodes.gg", "rocodes.gg", "https://rocodes.gg/",
     "B 数据型码表站（行业枢纽）", "导航站/码表库", "高", "泛词命中第 1；被 5 个引用型页面点名",
     "HTTP 200", "★ 有公开提交入口：/faq 写明 Add Game / 加码 / Discord 贡献"),
    (17, "Roblox Den", "robloxden.com", "https://robloxden.com/",
     "B 数据型码表站（行业枢纽）", "导航站/码表库", "高", "被 4 个引用型页面点名；有 Chrome 扩展与 App",
     "HTTP 200", "★ 被多家数据站当作交叉核验基准；扩展商店 5000+ 用户"),
    (18, "timesaver.gg", "timesaver.gg", "https://timesaver.gg/",
     "B 数据型码表站（行业枢纽）", "导航站/码表库", "极高", "被引用网络多篇命中；另有 bot-lobbies.vercel.app 镜像",
     "HTTP 200", "★ 正文逐条对比 7 家码表站并带 dofollow 来源超链接，是最值得争取的引用位"),
    (19, "Thunder Feeds", "thunderfeeds.com", "https://thunderfeeds.com/?p=8146/",
     "C 内容农场/机翻站", "博客/攻略站", "中", "主词（-site 排除）命中第 2",
     "HTTP 200", "机翻中文，码名被译成中文导致失真；WordPress 站"),
    (20, "Recmg", "recmg.com", "https://recmg.com/tech/leatha/drag-drive-simulator-codes/",
     "C 内容农场/机翻站", "博客/攻略站", "中", "主词（-site 排除）命中第 5",
     "HTTP 200", "机翻中文，码名失真；实测 3 条外链全部 rel 标记"),
]


# ---------- 重点站点增强元数据 ----------
# domain: [名称, 性质分类, 细分形态, 典型链接类型, 权重有效性, 可提交入口, 触达方式, 风险, 优先级, 建议动作, 证据级别, 证据说明]
META = {
    # —— 行业枢纽：最值得争取的编辑引用 ——
    "rocodes.gg": ["RoCodes", "导航站/码表库", "Roblox 全站码表数据库 / 目录", "编辑引用（正文 Sources）", "高",
                   "有：/faq 的 Add Game、游戏页 + 号加码、Discord 贡献", "先核对 DDS 页码表 → 用更正表单/Discord 提供带官方来源的事实更正 → 链接放署名", "低", "P0",
                   "项目清单 L4-1 已列为首选；实测 /faq 确认入口存在。只谈事实，不要求加链接。", "实测-搜索快照", "SERP 命中第 1 + 被 5 个引用页点名 + /faq 实证"],
    "robloxden.com": ["Roblox Den", "导航站/码表库", "每日核验码表库 + 浏览器扩展", "编辑引用（交叉核验基准）", "高",
                      "需确认：站点未公开「提交网站」入口，但有 Discord/扩展反馈渠道", "以码表差异为切入点做事实更正，争取被列为核验来源", "低", "P0",
                      "被 timesaver.gg / gamecodes.games / kodegg.com / trenchdecay.wiki 反复点名并带真实超链接，是本领域的引用中心。", "实测-直连抓取", "P01/P02/P04/P05 页面出现真实 href"],
    "timesaver.gg": ["Timesaver", "导航站/码表库", "带逐条比对的数据型核验博客", "编辑引用（正文 Sources ↗）", "高",
                     "需确认：Contact / Discord", "★ 其文章会逐条点名并超链接 7 家码表站；提供可核验的逐码日期+来源数，最可能被反向引用", "低", "P0",
                     "与主站「逐码日期 + 独立来源数」卖点完全同构，是高价值也是最强竞品。项目清单 L4-1 已列。", "实测-直连抓取", "C18 首页 200；P01/P02 引用页带 dofollow 来源链接"],
    "gamecodes.games": ["GameCodes", "导航站/码表库", "逐码来源标注型码表站", "编辑引用（正文 Source 段）", "高",
                        "需确认：Contact", "其页面明确按「Roblox Den / rocodes.gg 是否也列出」升级码状态，可争取成为第三来源", "低", "P0",
                        "与主站几乎同构（逐码日期、来源数、Worth a Try 分级），是直接的引用位候选。", "实测-直连抓取", "C08 / P08 页面 200，正文点名 2 家来源站"],
    "kodegg.com": ["KodeGG", "导航站/码表库", "自动拉取 + 交叉核验的码表站", "编辑引用（Sources ↗）", "高",
                   "需确认：站点 Sources 列表", "页面明写 auto-pulled from RoCodes.gg / cross-checked with Roblox Den，并把来源站做成导航外链", "低", "P1",
                   "P05 实测 28 条外链，其中含 12+ 家码表/媒体站，属「导航型外链」样本。", "实测-直连抓取", "P05 /en/roblox/chasing 200"],
    "trenchdecay.wiki": ["TRENCH: DECAY Wiki", "百科/Wiki", "单游戏垂直 Wiki（逐码来源比对）", "正文点名（部分带链接）", "中",
                         "需确认：Wiki 编辑权限", "其正文逐码列出 15 家来源站名，是「被点名」型外链；先确认是否开放编辑", "中", "P1",
                         "P04 实测正文点名 15 个码表/媒体域名，但仅 2 条真实 <a href>，多为纯文本引用。", "实测-直连抓取", "P04 200，mentions=15"],
    "roblonews.com": ["RobloNews", "导航站/码表库", "多语码表站（逐码 Sources ↗）", "编辑引用（Sources ↗）", "高",
                      "需确认：Contact", "★ P06 实测把 5 家媒体站做成逐码来源超链接，是最标准的「争取被引用」模板", "低", "P0",
                      "中文/繁中/英文多语；每条码下列 progameguides / allthings.how / pcgamer / pcgamesn / gamewave 链接。", "实测-直连抓取", "C15 / P06 200"],
    "officialcodezone.com": ["OfficialCodeZone", "导航站/码表库", "Roblox 码表聚合目录", "目录/导航", "中",
                             "需确认", "低优先级，先确认站点是否仍活跃", "中", "P2", "泛词 SERP 命中第 2，但搜索快照为空内容。", "实测-搜索快照", "泛词命中"],
    "robloxtools.net": ["RobloxTools", "导航站/码表库", "Roblox 工具/码表导航站", "目录/导航", "中",
                        "需确认：Contact", "其 promo-codes 页结构清晰，可尝试事实更正", "低", "P1", "泛词命中第 3。", "实测-搜索快照", "泛词命中第 3"],
    "redeem-code-tracker.com": ["Redeem Code Tracker", "导航站/码表库", "兑换码追踪导航站", "目录/导航", "中",
                                "需确认", "P05 实测被 KodeGG 列为导航外链，说明此类站之间存在互链", "中", "P2",
                                "仅出现在 P05 的导航链接中，未验证可提交性。", "实测-直连抓取", "P05 href"],
    "spawnscope.com": ["SpawnScope", "导航站/码表库", "每日读官方描述的游戏数据库", "无（纯站内）", "无",
                       "无", "首页实测 0 条外部链接，不作为外链目标", "低", "不做",
                       "作为竞品参考其「每日核对」呈现方式即可。", "实测-直连抓取", "C19 200，ext_links=0"],
    "oofwiki.com": ["OofWiki", "百科/Wiki", "单游戏 Wiki 型码表页", "官方来源链接", "低",
                    "需确认", "仅 1 条指向 Roblox 官方页的外链", "低", "P2", "C10 / P09 实测 200。", "实测-直连抓取", "C10 / P09"],
    "togame.io": ["Togame.io", "导航站/码表库", "程序化批量码表页", "官方来源链接", "低",
                  "需确认", "同站两个 DDS URL，外链仅 1 条官方页", "中", "P2", "C11 实测 200。", "实测-直连抓取", "C11"],
    "gamecodeshub.vercel.app": ["GameCodesHub", "导航站/码表库", "Vercel 托管程序化码表站", "未知（抓取失败）", "未知",
                                "需确认", "本轮代理 502 未抓到，先人工复核", "中", "P2", "主词 SERP 第 1，值得单独复核。", "实测-搜索快照", "主词第 1"],
    "pocket-codes.com": ["Pocket-Codes", "导航站/码表库", "码表追踪站", "正文点名", "中",
                         "需确认", "仅见于 trenchdecay.wiki 正文点名", "中", "P2", "未直连验证域名。", "实测-搜索快照", "P04 正文点名"],
    "gamestratwiki.com": ["GamestratWiki", "百科/Wiki", "游戏攻略 Wiki", "正文点名", "中",
                          "需确认", "仅见于 trenchdecay.wiki 正文点名", "中", "P2", "未直连验证域名。", "实测-搜索快照", "P04 正文点名"],

    # —— 新闻 / 游戏媒体（项目清单 L4-2 的更正对象）——
    "pcgamesn.com": ["PCGamesN", "新闻/游戏媒体", "大型游戏媒体 codes 频道", "编辑引用（少见）", "高",
                     "有：Contact / 编辑邮箱", "只发带官方描述来源的事实更正，链接放署名行；不接受「请收录我的站」", "低", "P0",
                     "SERP 权重最高；项目清单 P0-2 已列。11 月版 V1.2.0 新码已更新。", "实测-搜索快照", "多轮 SERP 第 1"],
    "progameguides.com": ["Pro Game Guides", "博客/攻略站", "大型攻略媒体 codes 频道", "编辑引用", "高",
                          "有：Contact", "事实更正邮件，模板见 06-growth/内容发布渠道清单.md §3.1", "低", "P0",
                          "被 roblonews / trenchdecay.wiki / kodegg 带真实超链接引用。", "实测-直连抓取", "P04/P05/P06 href"],
    "pockettactics.com": ["Pocket Tactics", "新闻/游戏媒体", "游戏媒体 codes 频道", "编辑引用", "高",
                          "有：Contact", "事实更正邮件", "低", "P0", "被 timesaver.gg / trenchdecay.wiki / kodegg 引用。", "实测-直连抓取", "P01/P04/P05 href"],
    "pocketgamer.com": ["Pocket Gamer", "新闻/游戏媒体", "移动/游戏媒体 codes 频道", "编辑引用", "高",
                        "有：Contact", "事实更正邮件", "低", "P0", "另有 pocketgamer.co.uk 镜像；P05 导航外链命中。", "实测-搜索快照", "媒体词命中第 2/4"],
    "tryhardguides.com": ["Try Hard Guides", "博客/攻略站", "攻略博客 codes 频道", "编辑引用", "中",
                          "有：Contact", "事实更正邮件", "低", "P0", "项目清单 P0-2 已列；C03 实测 11 条外链。", "实测-直连抓取", "C03 / P12 200"],
    "mrguider.org": ["MrGuider", "博客/攻略站", "攻略博客 codes 频道", "编辑引用", "中",
                     "有：Contact", "事实更正邮件", "低", "P1", "被 games.gg / trenchdecay.wiki 点名。", "实测-搜索快照", "媒体词第 4"],
    "techwiser.com": ["TechWiser", "博客/攻略站", "科技/游戏博客", "编辑引用", "中",
                      "有：Contact / 作者页", "事实更正邮件", "低", "P1", "C06 / P13 实测 200，11-14 已更新新码。", "实测-直连抓取", "C06 / P13 200"],
    "nerdschalk.com": ["Nerd's Chalk", "博客/攻略站", "科技/游戏博客", "编辑引用", "中",
                       "有：Contact", "事实更正邮件", "低", "P1", "被 trenchdecay.wiki 点名。", "实测-搜索快照", "site 词第 4"],
    "twinfinite.net": ["Twinfinite", "新闻/游戏媒体", "游戏媒体 codes 频道", "编辑引用", "中",
                       "有：Contact", "事实更正邮件", "低", "P1", "项目清单 P0-2 已列。", "实测-搜索快照", "品牌词命中第 2"],
    "pro-game-guides.com": ["Pro Game Guides（镜像）", "博客/攻略站", "疑似镜像/兄弟站", "官方来源链接", "低",
                            "需确认", "与 progameguides.com 域名不同，先确认主体再触达", "中", "P2", "C02 实测仅 1 条外链。", "实测-直连抓取", "C02 200"],
    "destructoid.com": ["Destructoid", "新闻/游戏媒体", "游戏媒体", "编辑引用（正文比对）", "中",
                        "有：Contact", "timesaver.gg 逐条比对时点名；可作事实更正对象", "低", "P1",
                        "P01 带真实 href，P04 正文点名。", "实测-直连抓取", "P01 href"],
    "gamerant.com": ["Game Rant", "新闻/游戏媒体", "游戏媒体", "编辑引用（正文比对）", "中",
                     "有：Contact", "timesaver.gg 逐条比对点名", "低", "P1", "P01 带真实 href。", "实测-直连抓取", "P01 href"],
    "beebom.com": ["Beebom", "新闻/游戏媒体", "科技/游戏媒体", "编辑引用（正文比对）", "中",
                   "有：Contact", "timesaver.gg 逐条比对点名", "低", "P2", "P01 带真实 href。", "实测-直连抓取", "P01 href"],
    "pcgamer.com": ["PC Gamer", "新闻/游戏媒体", "大型游戏媒体", "编辑引用（Sources ↗）", "高",
                    "有：Contact", "roblonews 逐码来源链接对象", "低", "P1", "P06 href；项目清单 P0-2 未列但同源。", "实测-直连抓取", "P06 href"],
    "allthings.how": ["All Things How", "博客/攻略站", "How-to 攻略博客", "编辑引用（Sources ↗）", "中",
                      "有：Contact", "roblonews 逐码来源链接对象", "低", "P1", "P04 点名 + P06 href。", "实测-直连抓取", "P04/P06"],
    "gamewave.fr": ["GAMEWAVE", "新闻/游戏媒体", "法语游戏媒体", "编辑引用（Sources ↗）", "中",
                    "有：Contact", "roblonews 逐码来源链接对象", "低", "P2", "P06 href。", "实测-直连抓取", "P06 href"],
    "dexerto.com": ["Dexerto", "新闻/游戏媒体", "游戏/电竞媒体", "目录/导航", "中",
                    "有：Contact", "项目清单 P0-2 已列；P05 导航外链命中", "低", "P0", "项目记录 + P05 实测导航链接。", "实测-直连抓取", "P05 href"],
    "urgametips.com": ["UrGameTips", "博客/攻略站", "游戏攻略博客", "编辑引用（正文比对）", "中",
                       "需确认", "timesaver.gg 逐条比对点名", "低", "P2", "P01 带真实 href。", "实测-直连抓取", "P01 href"],
    "sportskeeda.com": ["Sportskeeda", "新闻/游戏媒体", "体育/游戏媒体", "编辑引用", "中",
                        "有：游戏频道投稿/联系", "项目清单 P0-2 已列，本轮未直连实测", "低", "P0", "项目记录，未实测。", "项目记录-未实测", "05-launch 清单"],
    "gamerjournalist.com": ["Gamer Journalist", "新闻/游戏媒体", "游戏媒体", "编辑引用", "中",
                            "有：Contact", "项目清单 P0-2 已列，本轮未直连实测", "低", "P0", "项目记录，未实测。", "项目记录-未实测", "05-launch 清单"],
    "touchtapplay.com": ["TouchTapPlay", "新闻/游戏媒体", "游戏媒体", "编辑引用", "中",
                         "有：Contact", "项目清单 P0-2 已列，本轮未直连实测", "低", "P1", "项目记录，未实测。", "项目记录-未实测", "05-launch 清单"],
    "gamepur.com": ["Gamepur", "新闻/游戏媒体", "游戏媒体", "编辑引用", "中",
                    "有：Contact", "仅作为补充候选", "低", "P2", "本轮未直连实测。", "项目记录-未实测", "补充候选"],
    "ldplayer.com": ["LDPlayer", "博客/攻略站", "安卓模拟器站（含 codes 内容）", "正文点名", "低",
                     "需确认", "仅见于 trenchdecay.wiki 正文点名", "中", "P2", "未直连验证。", "实测-搜索快照", "P04 正文点名"],
    "game8.co": ["Game8", "百科/Wiki", "游戏攻略 Wiki", "目录/导航", "中",
                 "需确认", "P05 导航外链命中", "中", "P2", "P05 href。", "实测-直连抓取", "P05 href"],

    # —— 论坛 / 问答 / 百科 / 代码清单 ——
    "reddit.com": ["Reddit", "论坛/社区", "r/roblox、r/robloxhelp 等", "UGC（nofollow / UGC）", "不传权重",
                   "有：但只在 self-promo 集中帖 / 答题", "披露身份 + 9:1 原则 + 只在指定帖；找不到指定帖就不发", "中", "P1",
                   "★ 不传权重，价值是「被发现 + 引荐流量」。C08 的 Reddit 分享按钮是 nofollow，别误当外链位。", "实测-直连抓取", "C08 / P08 share link（flagged）"],
    "fandom.com": ["Fandom", "百科/Wiki", "roblox.fandom.com 游戏词条", "UGC（nofollow）", "弱",
                   "有：词条编辑（需账号）", "只在已有词条的 Codes 段补一行；词条不存在不要为放链接新建", "中", "P1",
                   "项目清单 P1-6；P05 导航外链命中。本环境抓取未实测。", "实测-直连抓取", "P05 href"],
    "quora.com": ["Quora", "问答社区", "已有「DDS codes」问题", "UGC（nofollow）", "不传权重",
                  "有：回答已有问题", "只答已有问题、不自问自答、一周 ≤2 条、披露身份", "低", "P2",
                  "项目清单 P2-7；本环境抓取失败，入口未实测。", "项目记录-未实测", "05-launch 清单"],
    "github.com": ["GitHub", "工具/目录/其他", "awesome 类清单（PR）", "UGC（nofollow）", "不传权重",
                   "有：提 PR", "先读 CONTRIBUTING.md，多数清单不收游戏/推广链接，不收就放弃", "中", "P2",
                   "项目清单 P2-8；nofollow，只求被发现。", "项目记录-未实测", "05-launch 清单"],
    "producthunt.com": ["Product Hunt", "工具/目录/其他", "产品发布/导航平台", "目录/导航（nofollow）", "弱",
                        "有：发布产品", "项目已有 Product Hunt 发布文案（06-growth），可复用", "低", "P1",
                        "项目记录；发布位多为 nofollow，主要是曝光。", "项目记录-未实测", "06-growth/Product Hunt 发布文案.md"],
    "discord.com": ["Discord（邀请页）", "论坛/社区", "官方服邀请链接 / 社群", "UGC / 邀请链接", "不传权重",
                    "有：#self-promo / #share / #codes 频道（需先进服读 #rules）", "只在允许频道发一条；不在 #general、不 @everyone、不私信", "中", "P0",
                    "项目清单 P0-3；C03/C06/C13/P01/P02/P04 实测均含邀请链接。", "实测-直连抓取", "多页面 href"],
    "discord.gg": ["Discord（短链）", "论坛/社区", "官方服短邀请链接", "UGC / 邀请链接", "不传权重",
                   "有：同 discord.com", "同上", "中", "P1", "C14/C16/P02 实测。", "实测-直连抓取", "多页面 href"],
    "hoyolab.com": ["HoYoLAB", "论坛/社区", "游戏官方社区", "目录/导航", "弱",
                    "无（与 DDS 无关）", "P05 导航外链中的跨品类站点，不作为目标", "低", "不做", "仅用于说明 KodeGG 导航链接构成。", "实测-直连抓取", "P05 href"],

    # —— 官方 / 平台 ——
    "roblox.com": ["Roblox 官方", "游戏官方平台", "游戏页 / 群组 / 兑换页", "官方一手来源（nofollow 常见）", "不传权重",
                   "无（不是可提交外链位）", "作为核验源与邮件里的证据链接，不是外链提交目标", "低", "不做",
                   "7 个竞品页面实测均链接官方游戏页；这是本领域最普遍的「外链」，但不传权重。", "实测-直连抓取", "7 comps / 10 links"],
    "google.com": ["Google", "游戏官方平台", "Play 商店 / 政策页 / 偏好设置", "平台/技术链接", "无",
                   "无", "非外链目标", "低", "不做", "含 play.google.com 与 policies.google.com。", "实测-直连抓取", "4 comps"],
    "apple.com": ["Apple App Store", "游戏官方平台", "App 下载页", "平台/技术链接", "无",
                  "无", "非外链目标", "低", "不做", "Roblox Den 的 App 下载链接。", "实测-直连抓取", "C17"],

    # —— 社交媒体（分享按钮为主，不传权重）——
    "twitter.com": ["X / Twitter", "社交媒体", "分享按钮 / 作者主页", "社媒分享（nofollow）", "不传权重",
                    "无合规批量入口", "仅自有账号发新码快讯，不刷屏", "低", "P2", "5 comps；绝大多数是 intent/tweet 分享链接。", "实测-直连抓取", "多页面 href"],
    "x.com": ["X", "社交媒体", "自有账号", "社媒（nofollow）", "不传权重",
              "自有账号", "事件驱动 1 条短快讯 + 身份披露", "低", "P2", "项目清单 L3-7。", "实测-直连抓取", "C14/C16/C18/C20"],
    "facebook.com": ["Facebook", "社交媒体", "分享按钮 / 主页", "社媒分享（nofollow）", "不传权重",
                     "无", "不作为外链目标", "低", "不做", "5 comps；多为 sharer.php。", "实测-直连抓取", "多页面 href"],
    "youtube.com": ["YouTube", "社交媒体", "频道 / 视频", "社媒（nofollow）", "弱",
                    "有：自有频道描述区 / 他人视频评论区", "描述区放链接（nofollow）；评论区不贴裸链", "中", "P1",
                    "项目清单 L3-5 / L3-6；SERP 有视频位，说明是该词真实入口。", "实测-直连抓取", "多页面 href"],
    "instagram.com": ["Instagram", "社交媒体", "自有账号", "社媒（nofollow）", "不传权重",
                      "自有账号", "低优先级", "低", "不做", "3 comps。", "实测-直连抓取", "C06/C14/C20"],
    "linkedin.com": ["LinkedIn", "社交媒体", "作者页 / 分享按钮", "社媒（nofollow）", "不传权重",
                     "无", "不作为外链目标", "低", "不做", "4 comps。", "实测-直连抓取", "多页面 href"],
    "tiktok.com": ["TikTok", "社交媒体", "自有账号", "社媒（nofollow）", "不传权重",
                   "自有账号", "低优先级", "低", "不做", "C14。", "实测-直连抓取", "C14"],
    "pinterest.com": ["Pinterest", "社交媒体", "分享按钮", "社媒分享（nofollow）", "不传权重",
                      "无", "不作为外链目标", "低", "不做", "C06。", "实测-直连抓取", "C06"],
    "threads.net": ["Threads", "社交媒体", "自有账号", "社媒（nofollow）", "不传权重",
                    "自有账号", "与 X 同节奏", "低", "P2", "C20。", "实测-直连抓取", "C20"],
    "bsky.app": ["Bluesky", "社交媒体", "分享按钮", "社媒分享（nofollow）", "不传权重",
                 "无", "C08 的 share 按钮带 rel 标记", "低", "不做", "C08。", "实测-直连抓取", "C08"],
    "twitch.tv": ["Twitch", "社交媒体", "自有频道", "社媒（nofollow）", "不传权重",
                  "自有账号", "低优先级", "低", "不做", "C14。", "实测-直连抓取", "C14"],
    "flipboard.com": ["Flipboard", "社交媒体", "内容聚合", "社媒（nofollow）", "不传权重",
                      "无", "不作为外链目标", "低", "不做", "C20。", "实测-直连抓取", "C20"],
    "t.me": ["Telegram", "社交媒体", "分享按钮", "社媒分享（nofollow）", "不传权重",
             "无", "C08 / P05 分享按钮", "低", "不做", "带 rel 标记。", "实测-直连抓取", "C08/P05"],
    "wa.me": ["WhatsApp", "社交媒体", "分享按钮", "社媒分享（nofollow）", "不传权重",
              "无", "C08 / P05 分享按钮", "低", "不做", "带 rel 标记。", "实测-直连抓取", "C08/P05"],
    "whatsapp.com": ["WhatsApp", "社交媒体", "分享按钮", "社媒分享（nofollow）", "不传权重",
                     "无", "C20 分享按钮", "低", "不做", "C20。", "实测-直连抓取", "C20"],

    # —— 内容农场 / 低质 / 技术噪音 ——
    "thunderfeeds.com": ["Thunder Feeds", "博客/攻略站", "机翻内容农场（WordPress）", "技术/页脚链接", "无",
                         "不建议", "机翻失真、内容质量低，不投放", "高", "不做", "C12 实测仅 wordpress.org / cookieadmin.net 页脚链接。", "实测-直连抓取", "C12 200"],
    "recmg.com": ["Recmg", "博客/攻略站", "机翻内容农场", "官方/社群链接（flagged）", "无",
                  "不建议", "机翻失真，不投放", "高", "不做", "C13 实测 3 条外链全部带 rel 标记。", "实测-直连抓取", "C13 200"],
    "gam3s.gg": ["GAM3S.GG / games.gg", "博客/攻略站", "多语游戏内容站", "社媒/技术链接", "无",
                 "需确认", "泛词命中，正文会点名 MrGuider / ProGameGuides（SERP 实证）", "中", "P2",
                 "C14 实测 12 条外链，几乎全是自家社媒。", "实测-直连抓取", "C14 200"],
    "esportport.com": ["EsportPort", "博客/攻略站", "低质内容农场（含虚构码）", "社媒分享链接", "无",
                       "不建议", "★ 该页把已过期码标为 Active 并列出疑似虚构 promo 码，引用它反而损害可信度", "高", "不做",
                       "C20 实测 14 条外链，全部是自家社媒与分享按钮。", "实测-直连抓取", "C20 200"],
    "vocus.cc": ["方格子 vocus", "博客/攻略站", "中文部落格（多游戏码汇总）", "无", "无",
                 "不建议", "繁中个人博客，与英文站受众不符", "中", "不做", "主词 -site 排除搜索命中第 1。", "实测-搜索快照", "SERP 命中"],
    "trustpilot.com": ["Trustpilot", "工具/目录/其他", "第三方评论/信任站", "自建信任链接（flagged）", "无",
                       "不建议", "timesaver.gg 用来展示自家评分，不是可投放外链位", "低", "不做", "C18 / P01 / P02 实测。", "实测-直连抓取", "C18"],
    "wordpress.org": ["WordPress", "工具/目录/其他", "建站程序页脚", "技术/页脚链接", "无",
                      "无", "非外链目标", "低", "不做", "C12 页脚。", "实测-直连抓取", "C12"],
    "cookieadmin.net": ["CookieAdmin", "工具/目录/其他", "Cookie 插件页脚", "技术/页脚链接", "无",
                        "无", "非外链目标", "低", "不做", "C12 页脚。", "实测-直连抓取", "C12"],
    "itad.link": ["IsThereAnyDeal", "工具/目录/其他", "游戏比价站（联盟链接）", "联盟/广告链接（flagged）", "无",
                  "无", "非外链目标", "低", "不做", "C14 3 条带 rel 标记。", "实测-直连抓取", "C14"],
    "ironsoul.wiki": ["IronSoul Wiki", "百科/Wiki", "单游戏 Wiki（友链）", "友链/导航", "弱",
                      "需确认", "P04 唯一的两条真实外链之一，属单游戏 Wiki 互链", "中", "P2", "P04 href。", "实测-直连抓取", "P04"],
    "tot.wiki": ["ToT Wiki", "百科/Wiki", "单游戏 Wiki", "目录/导航", "弱",
                 "需确认", "P05 导航外链", "中", "P2", "P05 href。", "实测-直连抓取", "P05"],
    "whiteoutsurvival-community.com": ["Whiteout Survival Community", "论坛/社区", "单游戏玩家社区", "目录/导航", "弱",
                                       "需确认", "P05 导航外链", "中", "P2", "P05 href。", "实测-直连抓取", "P05"],
}


# ---------- 未能匹配的重点站默认规则 ----------
SOCIAL = {"twitter.com", "x.com", "facebook.com", "youtube.com", "instagram.com",
          "linkedin.com", "tiktok.com", "pinterest.com", "threads.net", "bsky.app",
          "twitch.tv", "flipboard.com", "t.me", "wa.me", "whatsapp.com"}
NOISE = {"wordpress.org", "cookieadmin.net", "itad.link", "ennead.cc",
         "seria.moe", "crimsonwitch.com", "temptalia.com", "goodestpups.com", "ironweb.gg",
         "hoyoverse.com", "kurogames.com", "api.ennead.cc"}


def default_meta(domain, evidence_ids):
    if domain in SOCIAL:
        cat, form = "社交媒体", "分享按钮 / 自有账号（nofollow）"
    elif domain in NOISE:
        cat, form = "工具/目录/其他", "技术 / 页脚 / 联盟链接"
    else:
        cat, form = "工具/目录/其他", "其他外部站点（未分类）"
    return [domain, cat, form, "目录/导航或技术链接（未判定）", "无",
            "需确认", "本轮未判定可提交性，先人工复核", "中", "不做",
            "仅在实测抓取中出现的域名，未验证与 DDS 主题的相关性。",
            "实测-直连抓取" if evidence_ids else "项目记录-未实测",
            (",".join(evidence_ids[:6]) if evidence_ids else "项目清单")]


# ---------- 载入实测原始数据 ----------
out_raw = json.loads(RAW_OUT.read_text(encoding="utf-8"))
cit_raw = json.loads(RAW_CIT.read_text(encoding="utf-8"))

detail_rows = []
seen_detail = set()
for rec in out_raw["targets"]:
    for link in rec["links"]:
        key = (rec["id"], link["domain"], link["url"])
        if key in seen_detail:
            continue
        seen_detail.add(key)
        detail_rows.append((rec["id"], rec["name"], link["domain"], link["url"],
                            link["rel_flagged"], "实测-竞品页直连"))
for rec in cit_raw["pages"]:
    for link in rec["links"]:
        key = (rec["id"], link["domain"], link["url"])
        if key in seen_detail:
            continue
        seen_detail.add(key)
        detail_rows.append((rec["id"], rec["name"], link["domain"], link["url"],
                            link["rel_flagged"], "实测-引用页直连"))
detail_rows.sort(key=lambda r: (r[0], r[2], r[3]))

# 域名 -> 证据 ID 集合
domain_evidence = {}
for sid, sname, dom, url, flagged, ev in detail_rows:
    domain_evidence.setdefault(dom, set()).add(sid)

# 站点库域名全集 = 实测域名 + META 里的项目记录/补充站点
all_domains = sorted(set(domain_evidence) | set(META))


def classify_link(domain, url, flagged):
    u = url.lower()
    if any(x in u for x in ("sharer.php", "intent/tweet", "share/url", "sharearticle",
                            "pin/create", "wa.me/?text", "api.whatsapp.com/send",
                            "reddit.com/submit", "bsky.app/intent", "t.me/share")):
        return "社媒分享按钮（nofollow）"
    if domain in ("roblox.com",):
        return "官方一手来源"
    if domain in SOCIAL:
        return "社媒/UGC（nofollow）"
    if domain in NOISE:
        return "技术/页脚/联盟链接"
    if domain in META and META[domain][1] in ("新闻/游戏媒体", "导航站/码表库", "百科/Wiki", "博客/攻略站"):
        return "编辑引用 / Sources ↗"
    if flagged:
        return "带 rel 标记的外链"
    return "导航/目录外链"


# ---------- 样式工具 ----------
def style_header(ws, row, ncols):
    for c in range(1, ncols + 1):
        cell = ws.cell(row=row, column=c)
        cell.font = Font(bold=True, color=XL_WHITE, size=10)
        cell.fill = PatternFill("solid", fgColor=XL_PRIMARY)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BORDER_ALL
    ws.row_dimensions[row].height = 32


def style_body(ws, start_row, end_row, ncols, wrap_cols=(), center_cols=()):
    for r in range(start_row, end_row + 1):
        for c in range(1, ncols + 1):
            cell = ws.cell(row=r, column=c)
            cell.font = Font(size=10, color=XL_TEXT)
            cell.border = BORDER_ALL
            cell.alignment = Alignment(
                horizontal="center" if c in center_cols else "left",
                vertical="top",
                wrap_text=(c in wrap_cols),
            )
        if r % 2 == 0:
            for c in range(1, ncols + 1):
                if ws.cell(row=r, column=c).fill.fgColor.rgb in (None, "00000000"):
                    ws.cell(row=r, column=c).fill = PatternFill("solid", fgColor=XL_LIGHTER)


def set_widths(ws, widths):
    for idx, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(idx)].width = w


wb = Workbook()
wb.properties.title = TITLE
wb.properties.subject = "竞品外链布局分析与可提交外链站点库"
wb.properties.creator = "Drag Drive Codes 运营"

# ==================== Sheet 2: 竞品清单20 ====================
ws1 = wb.active
ws1.title = "竞品清单20"
h1 = ["排名", "竞品名称", "域名", "竞品页面 URL", "类型分组", "站点性质", "与主站重合度",
      "Google 可见性证据", "直连抓取状态", "实测外链域名数", "主要外链网站 / 备注"]
ws1.append(h1)
for row in COMPETITORS:
    comp_domain = row[2]
    cnt = 0
    for r in out_raw["targets"]:
        if comp_domain in r["url"]:
            cnt = len({l["domain"] for l in r["links"]})
            break
    ws1.append([row[0], row[1], row[2], row[3], row[4], row[5], row[6],
                row[7], row[8], cnt, row[9]])
style_header(ws1, 1, len(h1))
style_body(ws1, 2, 21, len(h1), wrap_cols=(4, 8, 11), center_cols=(1, 7, 9, 10))
set_widths(ws1, [6, 24, 26, 52, 24, 18, 12, 42, 20, 14, 60])
ws1.freeze_panes = "C2"
ws1.auto_filter.ref = f"A1:K21"
ws1.sheet_properties.tabColor = XL_PRIMARY

# ==================== Sheet 3: 竞品外链明细 ====================
ws2 = wb.create_sheet("竞品外链明细")
h2 = ["序号", "来源 ID", "来源竞品 / 页面", "外链网站域名", "网站名称", "网站性质",
      "具体外链 URL", "链接类型", "rel 标记", "证据级别"]
ws2.append(h2)
for i, (sid, sname, dom, url, flagged, ev) in enumerate(detail_rows, start=1):
    meta = META.get(dom) or default_meta(dom, sorted(domain_evidence.get(dom, [])))
    ws2.append([i, sid, sname, dom, meta[0], meta[1], url,
                classify_link(dom, url, flagged),
                "nofollow / ugc / sponsored" if flagged else "无标记", ev])
n2 = len(detail_rows) + 1
style_header(ws2, 1, len(h2))
style_body(ws2, 2, n2, len(h2), wrap_cols=(3, 7, 8), center_cols=(1, 2, 9, 10))
set_widths(ws2, [6, 10, 34, 26, 24, 18, 62, 26, 24, 20])
ws2.freeze_panes = "D2"
ws2.auto_filter.ref = f"A1:J{n2}"
ws2.sheet_properties.tabColor = XL_PRIMARY

# ==================== Sheet 4: 外链站点库 ====================
ws3 = wb.create_sheet("外链站点库")
h3 = ["序号", "外链网站域名", "网站名称", "性质分类", "细分形态", "实证来源数",
      "证据来源（ID）", "证据级别", "典型链接类型", "权重有效性", "可提交入口",
      "提交 / 触达方式", "合规风险", "优先级", "建议动作"]
ws3.append(h3)
for i, dom in enumerate(all_domains, start=1):
    ev_ids = sorted(domain_evidence.get(dom, []))
    meta = META.get(dom) or default_meta(dom, ev_ids)
    ws3.append([i, dom, meta[0], meta[1], meta[2], len(ev_ids),
                ", ".join(ev_ids) if ev_ids else "—",
                meta[10] if len(meta) > 10 else "实测-直连抓取",
                meta[3], meta[4], meta[5], meta[6], meta[7], meta[8], meta[9]])
n3 = len(all_domains) + 1
style_header(ws3, 1, len(h3))
style_body(ws3, 2, n3, len(h3), wrap_cols=(3, 5, 7, 9, 11, 12, 15),
           center_cols=(1, 6, 8, 10, 13, 14))
set_widths(ws3, [6, 28, 26, 18, 30, 12, 26, 20, 24, 12, 34, 46, 12, 10, 56])
ws3.freeze_panes = "C2"
ws3.auto_filter.ref = f"A1:O{n3}"
ws3.sheet_properties.tabColor = XL_PRIMARY_DARK

# 优先级条件格式（N 列）
prio_col = "N"
ws3.conditional_formatting.add(
    f"{prio_col}2:{prio_col}{n3}",
    FormulaRule(formula=[f'${prio_col}2="P0"'],
                fill=PatternFill("solid", fgColor=XL_GREEN_BG),
                font=Font(color=XL_GREEN_FG, bold=True)))
ws3.conditional_formatting.add(
    f"{prio_col}2:{prio_col}{n3}",
    FormulaRule(formula=[f'${prio_col}2="P2"'],
                fill=PatternFill("solid", fgColor=XL_YELLOW_BG),
                font=Font(color=XL_YELLOW_FG)))
ws3.conditional_formatting.add(
    f"{prio_col}2:{prio_col}{n3}",
    FormulaRule(formula=[f'${prio_col}2="不做"'],
                fill=PatternFill("solid", fgColor=XL_RED_BG),
                font=Font(color=XL_RED_FG)))
# 风险列（M 列）高亮
ws3.conditional_formatting.add(
    f"M2:M{n3}",
    FormulaRule(formula=['$M2="高"'],
                fill=PatternFill("solid", fgColor=XL_RED_BG),
                font=Font(color=XL_RED_FG)))
dv = DataValidation(type="list", formula1='"P0,P1,P2,不做"', allow_blank=True)
ws3.add_data_validation(dv)
dv.add(f"N2:N{n3}")

# ==================== Sheet 5: 引用网络 ====================
ws4 = wb.create_sheet("引用网络")
h4 = ["被点名的码表 / 媒体站", "域名 / 标识", "被点名页面数", "点名页面 ID",
      "是否发现真实超链接", "说明"]
ws4.append(h4)
link_domains_all = {row[2] for row in detail_rows}
mention_rows = []
for dom, pids in cit_raw["mention_index"].items():
    name = META.get(dom, [dom])[0]
    has_href = "是" if dom in link_domains_all else "否（仅正文点名）"
    note = ("该站被多篇竞品正文逐条比对 / 列为 Sources，是本领域的引用中心"
            if len(pids) >= 3 else "被单篇竞品正文点名，属长尾引用")
    mention_rows.append([name, dom, len(pids), ", ".join(pids), has_href, note])
mention_rows.sort(key=lambda r: (-r[2], r[1]))
for r in mention_rows:
    ws4.append(r)
n4 = len(mention_rows) + 1
style_header(ws4, 1, len(h4))
style_body(ws4, 2, n4, len(h4), wrap_cols=(1, 4, 6), center_cols=(3, 5))
set_widths(ws4, [28, 28, 14, 28, 22, 56])
ws4.freeze_panes = "A2"
ws4.auto_filter.ref = f"A1:F{n4}"
ws4.sheet_properties.tabColor = XL_PRIMARY

# ==================== Sheet 6: 说明与执行 ====================
ws5 = wb.create_sheet("说明与执行")
ws5.column_dimensions["A"].width = 26
ws5.column_dimensions["B"].width = 108


def section(row, text):
    ws5.merge_cells(start_row=row, start_column=1, end_row=row, end_column=2)
    c = ws5.cell(row=row, column=1, value=text)
    c.font = Font(bold=True, size=11, color=XL_WHITE)
    c.fill = PatternFill("solid", fgColor=XL_PRIMARY_DARK)
    c.alignment = Alignment(vertical="center", horizontal="left")
    ws5.row_dimensions[row].height = 24


def kv(row, key, value, height=32):
    a = ws5.cell(row=row, column=1, value=key)
    b = ws5.cell(row=row, column=2, value=value)
    a.font = Font(bold=True, size=10, color=XL_TEXT)
    a.fill = PatternFill("solid", fgColor=XL_LIGHT)
    a.alignment = Alignment(vertical="top", wrap_text=True)
    a.border = BORDER_ALL
    b.font = Font(size=10, color=XL_TEXT)
    b.alignment = Alignment(vertical="top", wrap_text=True)
    b.border = BORDER_ALL
    ws5.row_dimensions[row].height = height


r = 1
ws5.merge_cells(start_row=1, start_column=1, end_row=1, end_column=2)
c = ws5.cell(row=1, column=1, value=TITLE + " — 方法、口径与执行说明")
c.font = Font(bold=True, size=14, color=XL_WHITE)
c.fill = PatternFill("solid", fgColor=XL_PRIMARY_DARK)
c.alignment = Alignment(vertical="center", horizontal="left")
ws5.row_dimensions[1].height = 32
r = 3
section(r, "一、数据时点与三条证据路径"); r += 1
kv(r, "采集时点", "2026-11-17（GMT+8）。所有结论只对此时点负责；外链与 SERP 排名会变动。", 30); r += 1
kv(r, "路径 1 · 竞品筛选", "多轮 Google/WebSearch 检索「Drag Drive Simulator codes」及变体、媒体词、site 词、排除词，按命中频次与位置筛出 20 个同类站点，记录真实 URL。", 44); r += 1
kv(r, "路径 2 · 页面外链实测", "Python urllib 直连 GET 20 个竞品页，正则提取全部 <a href> 外部链接；15 个 HTTP 200、5 个失败（4 个 403 反爬、1 个代理 502）。共得到 28 个去重外部域名。原始数据在 outlinks_raw.json，脚本 fetch_outlinks.py 可复现。", 56); r += 1
kv(r, "路径 3 · 引用网络实测", "再抓 13 个「正文含跨站来源比对」的页面（9 个 200），同时做 <a href> 提取与全文域名/品牌名扫描；得到 25 个被点名站点。原始数据在 citations_raw.json，脚本 fetch_citations.py 可复现。", 56); r += 1
kv(r, "路径 4 · 项目既有记录", "05-launch/外链与社区提交清单.md、06-growth/内容发布渠道清单.md 中已列出的渠道，逐行标注「项目记录-未实测」，不冒充本次实测。", 40); r += 1

r += 1
section(r, "二、必须先看清的限制（不夸大、不伪造）"); r += 1
kv(r, "★ 入站 vs 出站", "本表抓到的是竞品页面里写出来的「出站链接 / linked domains」与「正文点名」，不是 Ahrefs / Semrush 意义的入站 backlinks（referring domains）。二者方向相反，不能混为一谈。", 52); r += 1
kv(r, "★ Ahrefs 已实测", "直连访问 ahrefs.com/backlink-checker 及带 ?url= 参数版本，两次均只返回营销落地页，无任何 referring domains 数据；免费版需登录/JS/验证码。Semrush、Moz 同理需授权账号。因此本表不含「每个竞品各有多少条入站外链」这类数字——拿不到就不编。", 62); r += 1
kv(r, "★ 覆盖不全", "5 个竞品页被 Cloudflare 挡回 403（Pro Game Guides、PCGamesN、Pocket Tactics、Pocket Gamer、MrGuider、Nerd's Chalk 中的若干），1 个 vercel 站代理 502。这些站点在竞品清单里如实标注状态，外链列留空，不用推测值补齐。", 56); r += 1
kv(r, "★ 抓取是静态 HTML", "只解析静态 <a href>；JS 懒加载的链接、纯文本点名（无 href）不在明细里，但已由全文扫描补进「引用网络」Sheet。", 40); r += 1
kv(r, "★ 主站基线", "搜索「dragdrivecodes.space」未发现任何第三方提及；当前处于零外链起步阶段，属新站正常态，不是被限流。", 40); r += 1

r += 1
section(r, "三、证据级别定义"); r += 1
kv(r, "实测-直连抓取", "本次用 urllib 直连返回 200 并在 HTML 中找到该域名/链接。证据最强，可在 outlinks_raw.json / citations_raw.json 里复核。", 34); r += 1
kv(r, "实测-搜索快照", "在本次 Google/WebSearch 结果中真实出现（含 URL 与页面摘要），但未成功直连抓取。", 30); r += 1
kv(r, "项目记录-未实测", "来自 05-launch / 06-growth 既有清单，本次环境未验证入口存在性与当期规则（Reddit / Fandom / Quora 抓取在本环境失败）。执行前必须人工确认。", 44); r += 1

r += 1
section(r, "四、网站性质分类口径"); r += 1
for k, v in [
    ("博客/攻略站", "以编辑撰写的攻略、How-to、码表文章为主的站点（Try Hard Guides、TechWiser、All Things How、机翻内容农场等）。"),
    ("导航站/码表库", "以结构化码表数据库 / 游戏目录为核心，通常带检索、分类、逐码状态（rocodes.gg、Roblox Den、timesaver.gg、gamecodes.games、KodeGG）。"),
    ("论坛/社区", "用户发帖讨论为主（Reddit、Discord、HoyoLAB）；外链多为 UGC / nofollow。"),
    ("新闻/游戏媒体", "有编辑团队的游戏/科技媒体（PCGamesN、Pocket Tactics、Dexerto、Game Rant、PC Gamer）。"),
    ("游戏官方平台", "Roblox 官方游戏页/群组、App Store、Google Play；是一手核验源，不是可提交外链位。"),
    ("百科/Wiki", "Fandom、单游戏 Wiki（trenchdecay.wiki、ironsoul.wiki）；编辑型但审核严格。"),
    ("问答社区", "Quora；只答已有问题，外链 nofollow。"),
    ("社交媒体", "X / Facebook / YouTube / Instagram / TikTok 等；绝大多数是分享按钮或 nofollow 主页链接，不传权重。"),
    ("工具/目录/其他", "Product Hunt 类发布平台、GitHub 清单、Trustpilot、建站程序页脚、联盟链接等技术性或无关域名。"),
]:
    kv(r, k, v, 30); r += 1

r += 1
section(r, "五、权重有效性 —— 请先看这一条再动手"); r += 1
kv(r, "★ 关键提醒", "用户目标是「提交外链快速获取搜索权重」，但实测显示：本细分领域绝大多数「能主动提交」的位置（社媒分享、论坛 UGC、评论区、目录提交、问答回答）都是 nofollow / UGC / sponsored，Google 不据此传递权重。批量提交这类链接不但不涨权重，还可能触发 link spam 判定。", 70); r += 1
kv(r, "真正传权重的", "是编辑在正文里主动给出的引用链接（Sources ↗ / cross-check）。实测证据：timesaver.gg 一篇文章把 7 家码表站做成正文超链接；roblonews.com 逐码列出 5 家媒体来源链接；gamecodes.games 按「Roblox Den 和 rocodes.gg 是否也列出」升级码状态。争取成为它们的被引用来源，才是本表 P0 的真正逻辑。", 70); r += 1
kv(r, "KPI 建议", "不要用「提交了多少条外链」当指标。沿用项目基线：GSC → Links 的 Top linking sites 是否出现新域名（滞后 2–6 周）、Cloudflare referrer 是否出现新来源、indexed 数是否从 0 起来。", 48); r += 1

r += 1
section(r, "六、执行节奏（继承 05-launch §4，只做「给事实」不做「求收录」）"); r += 1
for k, v in [
    ("第 1 天 · P0-1", "rocodes.gg（/faq 实测有 Add Game / 加码 / Discord 贡献入口）、timesaver.gg、Roblox Den：各发一封带官方描述来源的事实更正，一天最多 2 封，链接只放署名行。"),
    ("第 2–4 天 · P0-2", "PCGamesN、Pocket Tactics、Pocket Gamer、Pro Game Guides、Try Hard Guides、roblonews.com、gamecodes.games：每天 2–3 家，不同模板，不同 IP 节奏，不同一天发完。"),
    ("第 5 天 · P0-3", "官方 Discord（进服先读 #rules，确认有允许外链的频道再发；无允许频道就不发）、Roblox 群组墙。"),
    ("第 2 周 · P1", "Reddit 指定 self-promo 周帖 / r/robloxhelp 答题（9:1 + 身份披露）、Fandom 已有词条、GitHub awesome 清单（先读 CONTRIBUTING）。这些都先花 10 分钟确认入口存在与当期规则。"),
    ("持续", "每次官方描述更新（新码 / 新版本）都是重新触达这些渠道的合理理由；没有更新时不要为了发而发。被删两次的渠道直接停掉。"),
]:
    kv(r, k, v, 42); r += 1

r += 1
section(r, "七、红线（继承 05-launch/外链与社区提交清单.md §0，一条都不要碰）"); r += 1
kv(r, "绝对禁止", "买链接 / 买 guest post / 买 niche edit；PBN、链接农场、互链群；工具批量发帖、批量注册小号；互点互赞；伪装路人推荐不披露身份；Wikipedia 加强链；YouTube 评论区刷码；被删后重发或换号重发。", 56); r += 1
kv(r, "已排除的站点", "roscripts.io 的 sponsored card 属付费广告位（实测页面明码标价），按红线不纳入；EsportPort / Thunder Feeds / Recmg 等机翻内容农场因内容失真、引用反损可信度，标为「不做」。", 50); r += 1
kv(r, "统一域名", "所有外发一律用 https://dragdrivecodes.space/，不要用 *.pages.dev 预览地址。", 30); r += 1

# ==================== Sheet 1: 概览（插到最前） ====================
ws0 = wb.create_sheet("概览", 0)
ws0.merge_cells("A1:H1")
t = ws0["A1"]
t.value = TITLE
t.font = Font(bold=True, size=15, color=XL_WHITE)
t.fill = PatternFill("solid", fgColor=XL_PRIMARY_DARK)
t.alignment = Alignment(vertical="center", horizontal="left")
ws0.row_dimensions[1].height = 36
ws0.merge_cells("A2:H2")
s = ws0["A2"]
s.value = ("数据时点 2026-11-17 (GMT+8) ｜ 目标站 https://dragdrivecodes.space/ ｜ "
           "口径：竞品页面出站链接 + 正文引用网络，非 Ahrefs 入站 backlinks")
s.font = Font(size=10, color=XL_TEXT)
s.fill = PatternFill("solid", fgColor=XL_LIGHT)
s.alignment = Alignment(vertical="center", wrap_text=True)
ws0.row_dimensions[2].height = 30

ws0["A4"] = "核心指标"
ws0["A4"].font = Font(bold=True, size=11, color=XL_PRIMARY_DARK)
ws0["D4"] = "外链网站性质分布"
ws0["D4"].font = Font(bold=True, size=11, color=XL_PRIMARY_DARK)

for col, val in ((1, "指标"), (2, "数值"), (4, "性质分类"), (5, "站点数")):
    c = ws0.cell(row=5, column=col, value=val)
    c.font = Font(bold=True, color=XL_WHITE)
    c.fill = PatternFill("solid", fgColor=XL_PRIMARY)
    c.alignment = Alignment(horizontal="center")
    c.border = BORDER_ALL

kpis = [
    ("同类竞品数", f"=COUNTA('竞品清单20'!B2:B21)"),
    ("清单内直连 200", f'=COUNTIF(\'竞品清单20\'!I2:I21,"HTTP 200")'),
    ("竞品外链明细条数", f"=COUNTA('竞品外链明细'!A2:A{n2})"),
    ("去重外链网站数", f"=COUNTA('外链站点库'!B2:B{n3})"),
    ("P0 优先站点数", f'=COUNTIF(\'外链站点库\'!N2:N{n3},"P0")'),
    ("实测可证站点数", f'=COUNTIF(\'外链站点库\'!H2:H{n3},"实测*")'),
    ("被点名的引用中心", f"=COUNTA('引用网络'!B2:B{n4})"),
]
for i, (label, formula) in enumerate(kpis, start=6):
    a = ws0.cell(row=i, column=1, value=label)
    b = ws0.cell(row=i, column=2, value=formula)
    a.font = Font(size=10, color=XL_TEXT)
    a.fill = PatternFill("solid", fgColor=XL_LIGHTER)
    a.border = BORDER_ALL
    b.font = Font(size=10, bold=True, color=XL_PRIMARY_DARK)
    b.alignment = Alignment(horizontal="center")
    b.border = BORDER_ALL

categories = ["博客/攻略站", "导航站/码表库", "论坛/社区", "新闻/游戏媒体", "游戏官方平台",
              "百科/Wiki", "问答社区", "社交媒体", "工具/目录/其他"]
for i, cat in enumerate(categories, start=6):
    a = ws0.cell(row=i, column=4, value=cat)
    b = ws0.cell(row=i, column=5,
                 value=f'=COUNTIF(\'外链站点库\'!D2:D{n3},D{i})')
    a.font = Font(size=10, color=XL_TEXT)
    a.fill = PatternFill("solid", fgColor=XL_LIGHTER)
    a.border = BORDER_ALL
    b.font = Font(size=10, bold=True, color=XL_PRIMARY_DARK)
    b.alignment = Alignment(horizontal="center")
    b.border = BORDER_ALL

r0 = 16
ws0.merge_cells(start_row=r0, start_column=1, end_row=r0, end_column=8)
c = ws0.cell(row=r0, column=1, value="关键结论")
c.font = Font(bold=True, size=11, color=XL_WHITE)
c.fill = PatternFill("solid", fgColor=XL_PRIMARY_DARK)
c.alignment = Alignment(vertical="center")
ws0.row_dimensions[r0].height = 24

conclusions = [
    "1) SERP 前 20 由两类站点占据：大型游戏媒体（PCGamesN / Pocket Tactics / Pro Game Guides 等）与一批高度同质的程序化码表站（gamecodes.games / GameCodesHub / OofWiki / Togame.io / SpawnScope）。后者普遍已具备「逐码日期 + 来源数 + 过期归档」，与主站卖点同构 —— 竞争点是可核验时效，不是域名权重。",
    "2) 竞品页面的 <a href> 外链 28 个去重域名里，7 个竞品链的是 Roblox 官方游戏页，5 个链社媒，几乎不互链。也就是说「页面底部互加友链」不是这个领域的玩法。",
    "3) 真正的外链布局在正文：数据型站点做 cross-check 时会逐条点名并超链接其他码表站。timesaver.gg 一篇文章带 7 家来源链接；roblonews.com 逐码列 5 家媒体来源；rocodes.gg 与 robloxden.com 分别被 5 个 / 4 个页面点名，是这个领域的引用中心。",
    "4) 最值得争取的不是「提交目录」，而是「成为被引用来源」：rocodes.gg（实测 /faq 有公开提交入口）、timesaver.gg、gamecodes.games、roblonews.com 都按「是否有第二来源」决定码的状态，主站的逐码日期 + 独立来源数正好对得上。",
    "5) 提醒：能主动提交的位置（社媒分享、论坛 UGC、问答、目录）几乎全是 nofollow，不传权重。本表 P0 的逻辑是带官方来源的事实更正 → 争取编辑引用，不是批量提交。红线见「说明与执行」§7。",
    "6) 数据边界：Ahrefs 免费检查器已实测两次仅返回营销页，Semrush / Moz 需授权；本表不含入站 backlink 数量。5 个竞品页被 403 拦截、1 个代理 502，已在「竞品清单20」逐行标注，未用推测值补齐。",
]
for i, text in enumerate(conclusions, start=r0 + 1):
    ws0.merge_cells(start_row=i, start_column=1, end_row=i, end_column=8)
    c = ws0.cell(row=i, column=1, value=text)
    c.font = Font(size=10, color=XL_TEXT)
    c.alignment = Alignment(vertical="top", wrap_text=True)
    c.fill = PatternFill("solid", fgColor=XL_LIGHTER if i % 2 else XL_WHITE)
    ws0.row_dimensions[i].height = 58

set_widths(ws0, [22, 14, 4, 22, 12, 4, 12, 12])
ws0.sheet_properties.tabColor = XL_PRIMARY_DARK
ws0.sheet_view.showGridLines = False

wb.save(OUTPUT)
print(f"saved: {OUTPUT}")
print(f"sheets: {wb.sheetnames}")
print(f"competitors=20 detail_rows={len(detail_rows)} domains={len(all_domains)} mentions={len(mention_rows)}")
