import os
import sqlite3
import requests
import time
import re
from google import genai
from datetime import datetime

# ==========================================
# 配置区（所有变量都在这里统一定义）
# ==========================================
raw_key = os.environ.get("GEMINI_API_KEY", "")
clean_key = raw_key.strip('"\' ')
client = genai.Client(api_key=clean_key)
MODEL_NAME = "gemini-flash-latest"

# 广撒网关键词（只要标题含有这些词就进入下一步筛选）
TARGET_KEYWORDS = [
    'data', 'analyst', 'business', 'analytics', 'product',
    'strategy', 'operations', 'process', 'marketing',
    'finance', 'financial', 'insights', 'reporting', 'growth'
]

# ⭐⭐⭐ 三星首选岗位关键词碎片（标题含有这些词直接加分）
TOP_TITLE_KEYWORDS = [
    'data analyst', 'business analyst', 'analytics analyst',
    'insights analyst', 'reporting analyst', 'analytics associate',
    'business process', 'operations analyst', 'process analyst',
    'marketing analyst', 'growth analyst', 'campaign analyst',
    'marketing associate', 'digital analyst',
    'financial analyst', 'finance analyst', 'fp&a',
    'financial associate', 'finance associate',
    'product analyst', 'product associate',
    'strategy analyst', 'strategy associate',
]

# 排除高级别岗位
EXCLUDE_SENIORITY = [
    'senior', 'sr', 'sr.', 'manager', 'staff', 'lead',
    'director', 'head', 'principal', 'vp', 'president',
    'supervisor', 'counsel'
]

# 排除不支持 OPT 的岗位
EXCLUDE_KEYWORDS = [
    "without sponsorship", "no visa sponsorship",
    "sponsorship not available",
    "us citizen or permanent resident only",
    "must be a u.s. citizen", "security clearance"
]

DB_PATH = "jobs.db"

MY_PROFILE = """
Education:
- Master of Science in Business Analytics, University of Florida (GPA: 3.94/4)
- Bachelor of Science in Finance, Jiangxi University of Finance and Economics (GPA: 91.05/100, Top 5%)

Technical Skills: Python, SQL, R, Tableau, Excel, Stata, Zapier

Experience:
- Data/Business Process Analyst Intern at Tomorrow Advancing Life: increased event participation by 18%, raised group-purchase conversion rate to 58%, lowered complaint rate by 21%.
- Subject Matter Expert at USDA-AMS: data wrangling, Python/Jupyter pipelines, heatmap visualizations, DINOv2 implementation.

Status: F1 visa, STEM OPT eligible, seeking entry-level analyst roles.
"""

# ==========================================
# 公司列表
# ==========================================
def get_all_companies():
    companies = []
    
    greenhouse_companies = [
        # 科技/SaaS
        'discord', 'notion', 'duolingo', 'airbnb', 'brex',
        'dropbox', 'intercom', 'mixpanel', 'twilio', 'asana',
        'airtable', 'carta', 'lattice', 'rippling', 'gusto',
        'miro', 'figma', 'canva', 'loom', 'zapier',
        'calendly', 'typeform', 'hotjar', 'amplitude', 'segment',
        'heap', 'pendo', 'fullstory', 'contentsquare', 'medallia',
        'qualtrics', 'surveymonkey', 'docusign', 'box', 'dropbox',
        'zendesk', 'freshworks', 'hubspot', 'salesloft', 'outreach',
        'gong', 'chorus', 'clari', 'highspot', 'seismic',
        'drift', 'intercom', 'front', 'linear', 'notion',
        'coda', 'roam', 'obsidian', 'craft', 'slite',
        # 金融科技
        'betterment', 'chime', 'sofi', 'nerdwallet', 'creditkarma',
        'mint', 'personalcapital', 'wealthfront', 'acorns', 'stash',
        'robinhood', 'webull', 'tastytrade', 'alpaca', 'tradier',
        'plaid', 'yodlee', 'mx', 'finicity', 'quovo',
        'stripe', 'braintree', 'adyen', 'checkout', 'recurly',
        'chargebee', 'zuora', 'maxio', 'paddle', 'fastspring',
        'affirm', 'afterpay', 'sezzle', 'splitit', 'paidy',
        'marqeta', 'galileo', 'synapse', 'unit', 'bond',
        'green-dot', 'chime', 'varo', 'current', 'dave',
        # 保险科技
        'lemonade', 'oscar', 'clover', 'hippo', 'root',
        'metromile', 'clearcover', 'branch', 'kin', 'openly',
        'pie-insurance', 'coterie', 'next-insurance', 'hiscox', 'coalition',
        # 电商/消费
        'warbyparker', 'allbirds', 'glossier', 'casper', 'chewy',
        'wayfair', 'poshmark', 'thredup', 'tradesy', 'vestiaire',
        'stockx', 'goat', 'flight-club', 'stadium-goods', 'grailed',
        'wish', 'tophatter', 'vroom', 'carvana', 'shift',
        # 医疗健康
        'hims', 'teladoc', 'zocdoc', 'headspace', 'calm',
        'noom', 'ro', 'hers', 'nurx', 'thirty-madison',
        'cerebral', 'brightside', 'lyra', 'spring-health', 'modern-health',
        'cityblock', 'oscar', 'clover', 'devoted', 'alignment',
        # 教育科技
        'duolingo', 'coursera', 'udemy', 'skillshare', 'masterclass',
        'chegg', 'varsitytutors', 'outschool', 'synthesis', 'age-of-learning',
        # 物流/出行
        'lyft', 'bird', 'lime', 'spin', 'tier',
        'flexport', 'shipbob', 'shipstation', 'easypost', 'shippo',
        'project44', 'fourkites', 'macropoint', 'descartes', 'e2open',
        # 房地产科技
        'opendoor', 'offerpad', 'knock', 'orchard', 'flyhomes',
        'compass', 'side', 'homie', 'trelora', 'rex',
        # 人力资源科技
        'greenhouse', 'lever', 'workday', 'bamboohr', 'namely',
        'rippling', 'gusto', 'justworks', 'trinet', 'insperity',
        'lattice', 'culture-amp', 'leapsome', 'betterworks', 'reflektive',
        # 数据/AI
        'databricks', 'snowflake', 'dbt-labs', 'fivetran', 'stitch',
        'talend', 'informatica', 'mulesoft', 'boomi', 'jitterbit',
        'dataiku', 'alteryx', 'rapidminer', 'knime', 'sas',
        'palantir', 'c3ai', 'h2oai', 'datarobot', 'domino-data-lab',
        # 咨询/专业服务
        'mckinsey', 'bcg', 'bain', 'deloitte', 'pwc',
        'ey', 'kpmg', 'accenture', 'ibm', 'cognizant',
        # 广告/媒体科技
        'the-trade-desk', 'pubmatic', 'magnite', 'criteo', 'taboola',
        'outbrain', 'sharethrough', 'triplelift', 'verizon-media', 'yahoo',
    ]
    
    # 自动去重
    seen = set()
    unique_companies = []
    for name in greenhouse_companies:
        if name not in seen:
            seen.add(name)
            unique_companies.append({'name': name, 'type': 'greenhouse'})
    
    print(f"✅ Greenhouse: {len(unique_companies)} 家公司")
    print(f"📊 目标公司总数: {len(unique_companies)} 家\n")
    return unique_companies

# ==========================================
# 数据库初始化
# ==========================================
def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS jobs (
            job_id    TEXT PRIMARY KEY,
            company   TEXT,
            title     TEXT,
            url       TEXT,
            ai_score  TEXT,
            ai_advice TEXT,
            date_found TEXT
        )
    ''')
    conn.commit()
    conn.close()

# ==========================================
# 辅助函数
# ==========================================
def get_job_description(url):
    try:
        res = requests.get(url, timeout=5)
        return res.text.lower()
    except:
        return ""

def is_opt_friendly(jd_text):
    for keyword in EXCLUDE_KEYWORDS:
        if keyword in jd_text:
            return False
    return True

def get_job_description(url):
    """抓取岗位 JD 全文"""
    try:
        res = requests.get(url, timeout=5)
        return res.text.lower()
    except:
        return ""

def is_opt_friendly(jd_text):
    """检查是否包含明确拒绝国际生的条款"""
    exclude_keywords = [
        "without sponsorship",
        "no visa sponsorship",
        "sponsorship not available",
        "sponsorship is not available",
        "we are unable to sponsor",
        "unable to provide sponsorship",
        "us citizen or permanent resident only",
        "must be a u.s. citizen",
        "security clearance required",
        "active clearance",
        "must be authorized to work without",
    ]
    for keyword in exclude_keywords:
        if keyword in jd_text:
            return False
    return True

def is_entry_level(jd_text):
    """过滤掉要求超过3年经验的岗位"""
    pattern = r'(\d+)\+?\s*(?:to\s*\d+\s*)?years?\s*(?:of\s*)?(?:professional\s*|relevant\s*|work\s*)?experience'
    matches = re.findall(pattern, jd_text.lower())
    for match in matches:
        years = int(match)
        if years > 3:
            return False
    return True

def calculate_star_rating(title, jd_text):
    """本地规则打分，完全不消耗 API"""
    title_lower = title.lower()
    jd_lower = jd_text.lower() if jd_text else ""

    core_skills = ['python', 'sql', 'tableau', 'stata', 'r', 'excel']

    score = 1  # 通过初筛至少 1 星

    # 加分项1：标题命中首选岗位关键词
    if any(t in title_lower for t in TOP_TITLE_KEYWORDS):
        score += 1

    # 加分项2：JD 里至少提到 2 个你会的技能
    skill_match_count = sum(1 for s in core_skills if s in jd_lower)
    if skill_match_count >= 2:
        score += 1

    score = min(score, 3)
    stars = "⭐" * score
    matched_skills = [s for s in core_skills if s in jd_lower]
    advice = f"匹配技能: {', '.join(matched_skills).title()}" if matched_skills else "泛商科/分析岗位"

    return stars, advice

# ==========================================
# 主程序
# ==========================================
def run_scraper():
    init_db()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    companies = get_all_companies()
    print(f"🚀 开始自动抓取，目标公司总数: {len(companies)} 家\n")

    for comp in companies:
        c_name = comp['name']
        c_type = comp['type']
        print(f"⏳ 正在扫描 {c_name} ...")

        if c_type == "greenhouse":
            url = f"https://boards-api.greenhouse.io/v1/boards/{c_name}/jobs"
        else:
            url = f"https://api.lever.co/v0/postings/{c_name}?mode=json"

        try:
            res = requests.get(url, timeout=10)
            if res.status_code != 200:
                print(f"  ⚠️ 返回状态码 {res.status_code}，跳过")
                continue

            jobs = res.json().get('jobs', []) if c_type == "greenhouse" else res.json()
            print(f"  📥 原始岗位数: {len(jobs)} 个")

            for job in jobs:
                title   = job.get('title', '') if c_type == "greenhouse" else job.get('text', '')
                job_url = job.get('absolute_url', '') if c_type == "greenhouse" else job.get('hostedUrl', '')
                job_id  = str(job.get('id', ''))
                title_lower = title.lower()

                # 1. 过滤高级别岗位
                if any(s in title_lower.split() for s in EXCLUDE_SENIORITY) or "manager" in title_lower:
                    print(f"  ⏭️ 级别过高，自动跳过: {title}")
                    continue

                # 2. 关键词粗筛
                if not any(k in title_lower for k in TARGET_KEYWORDS):
                    continue

                # 3. 去重
                cursor.execute("SELECT job_id FROM jobs WHERE job_id=?", (job_id,))
                if cursor.fetchone():
                    continue

                # 4. 抓取 JD 全文
                jd_text = get_job_description(job_url)

                # 5. OPT 检查
                if not is_opt_friendly(jd_text):
                    print(f"  ⏭️ 发现拒收 OPT 条款，自动跳过: {title}")
                    continue

                # 6. 经验年限检查
                if not is_entry_level(jd_text):
                    print(f"  ⏭️ 经验要求过高，自动跳过: {title}")
                    continue

                # 7. 本地星级评分
                stars, advice = calculate_star_rating(title, jd_text)

        except Exception as e:
            print(f"❌ 抓取 {c_name} 时出错: {e}")

    conn.close()
    print("\n🎉 今日抓取任务完成！")

if __name__ == "__main__":
    run_scraper()