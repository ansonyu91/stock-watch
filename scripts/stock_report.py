#!/usr/bin/env python3
"""美股行情报告 - 定时推送微信"""

import urllib.request
import json
import re
import os

# ===== 配置 =====
SENDKEY = "SCT337737TI9h5gqXh0H44miTIEdeRbrZ5"
PUSH_URL = f"https://sctapi.ftqq.com/{SENDKEY}.send"

TICKERS = {
    # 指数
    ".IXIC":  ("NASDAQ", "指数"),
    ".SPX":   ("S&P 500", "指数"),
    ".DJI":   ("道琼斯", "指数"),
    # 关键标的
    "SMCI":   ("超微电脑", "关注"),
    "INTC":   ("英特尔", "关注"),
    # 大盘科技
    "NVDA":   ("英伟达", "科技"),
    "GOOGL":  ("谷歌", "科技"),
    "AMZN":   ("亚马逊", "科技"),
    "MSFT":   ("微软", "科技"),
    "META":   ("Meta", "科技"),
    "AAPL":   ("苹果", "科技"),
    "TSLA":   ("特斯拉", "科技"),
    "AMD":    ("AMD", "科技"),
    # 情绪指标
    ".VIX":   ("VIX恐慌指数", "情绪"),
}


def fetch_quote(ticker):
    """从CNBC拉取报价"""
    url = f"https://quote.cnbc.com/quote-html-webservice/quote.htm?symbols={ticker}&requestMethod=detailed"
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    })
    resp = urllib.request.urlopen(req, timeout=10)
    data = resp.read().decode("utf-8", errors="ignore")

    fields = {}
    for m in re.finditer(r'<(\w+)>([^<]*)</\1>', data):
        fields[m.group(1)] = m.group(2)

    def to_float(v):
        try:
            return float(v.replace(",", ""))
        except:
            return None

    return {
        "price": fields.get("last", "N/A"),
        "change": fields.get("change_pct", "N/A"),
        "yr_high": fields.get("yrhiprice", "N/A"),
        "yr_low": fields.get("yrloprice", "N/A"),
        "name": fields.get("name", ticker),
        "price_f": to_float(fields.get("last")),
        "yr_high_f": to_float(fields.get("yrhiprice")),
        "yr_low_f": to_float(fields.get("yrloprice")),
    }


def build_report():
    """生成推送内容"""
    
    print("正在获取行情数据...")
    results = {}
    for ticker in TICKERS:
        try:
            results[ticker] = fetch_quote(ticker)
        except Exception as e:
            results[ticker] = {"error": str(e), "name": ticker}

    # 构建标题
    nasdaq = results.get(".IXIC", {})
    sp = results.get(".SPX", {})

    def safe_change(val):
        try:
            v = float(val)
            return f"{v:+.2f}%"
        except:
            return "N/A"

    title = f"美股晨报 | NASDAQ: {nasdaq.get('price', 'N/A')} ({safe_change(nasdaq.get('change'))})"

    # 构建内容
    lines = []
    lines.append(f"📊 **指数**")
    for t in [".IXIC", ".SPX", ".DJI"]:
        r = results.get(t, {})
        if "error" in r:
            continue
        name = r.get("name", t)
        price = r.get("price", "N/A")
        chg = safe_change(r.get("change"))
        yr_hi = r.get("yr_high", "N/A")
        yr_lo = r.get("yr_low", "N/A")
        
        # 距高点的距离
        dist = ""
        if r.get("price_f") and r.get("yr_high_f"):
            d = (r["price_f"] / r["yr_high_f"] - 1) * 100
            dist = f" 距高{d:+.1f}%"
        
        lines.append(f"• **{name}**: ${price}  {chg}{dist}")

    lines.append("")
    lines.append(f"📌 **关注标的**")
    for t in ["SMCI", "INTC"]:
        r = results.get(t, {})
        if "error" in r:
            continue
        name = TICKERS[t][0]
        price = r.get("price", "N/A")
        chg = safe_change(r.get("change"))
        yr_hi = r.get("yr_high", "N/A")
        yr_lo = r.get("yr_low", "N/A")
        
        dist_hi = ""
        dist_lo = ""
        if r.get("price_f") and r.get("yr_high_f"):
            d = (r["price_f"] / r["yr_high_f"] - 1) * 100
            dist_hi = f" 高{d:+.1f}%"
        if r.get("price_f") and r.get("yr_low_f"):
            d = (r["price_f"] / r["yr_low_f"] - 1) * 100
            dist_lo = f" 低{d:+.1f}%"
        
        lines.append(f"• **{name} ({t})**: ${price}  {chg}{dist_hi}{dist_lo}")

    lines.append("")
    lines.append(f"⚡ **科技七巨头**")
    for t in ["NVDA", "GOOGL", "AMZN", "MSFT", "META", "AAPL", "TSLA"]:
        r = results.get(t, {})
        if "error" in r:
            continue
        name = TICKERS[t][0]
        price = r.get("price", "N/A")
        chg = safe_change(r.get("change"))
        
        # 距高点距离
        dist_str = ""
        if r.get("price_f") and r.get("yr_high_f"):
            d = (r["price_f"] / r["yr_high_f"] - 1) * 100
            if d < -15:
                dist_str = f" 📉距高{d:.1f}%"
            elif d > -3:
                dist_str = f" 🔥新高"
            else:
                dist_str = f" 距高{d:.1f}%"
        
        lines.append(f"• {name}: ${price}  {chg}{dist_str}")

    vi = results.get(".VIX", {})
    if "error" not in vi:
        vix_price = vi.get("price", "N/A")
        lines.append("")
        lines.append(f"😨 **VIX恐慌指数**: ${vix_price}",)
        try:
            vf = float(vix_price)
            if vf < 14:
                lines.append(f"  极度贪婪 ⚠️ 市场过于乐观")
            elif vf < 18:
                lines.append(f"  中等偏低")
            elif vf < 25:
                lines.append(f"  中等恐慌")
            else:
                lines.append(f"  高度恐慌")
        except:
            pass

    lines.append("")
    lines.append("---")
    lines.append("🔄 数据来源: CNBC | 自动推送 | 不构成投资建议")

    content = "\n".join(lines)
    return title, content


def push(title, content):
    """推送消息到微信"""
    payload = {
        "title": title,
        "desp": content,
    }
    data = urllib.parse.urlencode(payload).encode()
    req = urllib.request.Request(PUSH_URL, data=data, method="POST")
    resp = urllib.request.urlopen(req, timeout=15)
    result = json.loads(resp.read())
    return result


if __name__ == "__main__":
    import urllib.parse
    
    print("生成行情报告...")
    title, content = build_report()
    
    print("推送到微信...")
    result = push(title, content)
    
    if result.get("code") == 0:
        print(f"✅ 推送成功! 消息ID: {result.get('data', {}).get('pushid', 'N/A')}")
    else:
        print(f"❌ 推送失败: {result}")
