#!/usr/bin/env python3
"""每日 GitHub 热门项目抓取 + 邮件推送"""

import requests
from bs4 import BeautifulSoup
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os
from datetime import datetime

def fetch_trending(language="", since="daily"):
    """抓取 GitHub Trending 页面"""
    url = f"https://github.com/trending/{language}?since={since}"
    headers = {"User-Agent": "Mozilla/5.0"}
    
    try:
        resp = requests.get(url, headers=headers, timeout=30)
        resp.raise_for_status()
    except Exception as e:
        print(f"抓取失败: {e}")
        return []
    
    soup = BeautifulSoup(resp.text, "html.parser")
    articles = soup.select("article.Box-row")
    
    projects = []
    for article in articles[:20]:  # 取前20个
        # 项目名
        h2 = article.select_one("h2 a")
        if not h2:
            continue
        repo_path = h2.get("href", "").strip("/")
        
        # 描述
        p = article.select_one("p")
        desc = p.get_text(strip=True) if p else "暂无描述"
        
        # 语言
        lang_span = article.select_one("[itemprop='programmingLanguage']")
        lang = lang_span.get_text(strip=True) if lang_span else "-"
        
        # Star 数
        stars_links = article.select("a.Link--muted")
        stars = stars_links[0].get_text(strip=True) if stars_links else "0"
        
        # 今日新增
        today_stars = article.select_one("span.d-inline-block.float-sm-right")
        today = today_stars.get_text(strip=True) if today_stars else "0"
        
        projects.append({
            "repo": repo_path,
            "desc": desc,
            "lang": lang,
            "stars": stars,
            "today": today,
            "url": f"https://github.com/{repo_path}"
        })
    
    return projects

def format_email(projects):
    """格式化邮件内容"""
    date_str = datetime.now().strftime("%Y-%m-%d")
    
    html = f"""
    <html>
    <body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px;">
        <h1 style="color: #24292e; border-bottom: 2px solid #e1e4e8; padding-bottom: 10px;">
            🔥 GitHub 每日热门项目 - {date_str}
        </h1>
        <p style="color: #586069; font-size: 14px;">
            来源: <a href="https://github.com/trending">github.com/trending</a>
        </p>
        <table style="width: 100%; border-collapse: collapse; margin-top: 20px;">
            <thead>
                <tr style="background-color: #f6f8fa;">
                    <th style="padding: 12px; text-align: left; border: 1px solid #e1e4e8;">#</th>
                    <th style="padding: 12px; text-align: left; border: 1px solid #e1e4e8;">项目</th>
                    <th style="padding: 12px; text-align: left; border: 1px solid #e1e4e8;">描述</th>
                    <th style="padding: 12px; text-align: center; border: 1px solid #e1e4e8;">语言</th>
                    <th style="padding: 12px; text-align: center; border: 1px solid #e1e4e8;">总Star</th>
                    <th style="padding: 12px; text-align: center; border: 1px solid #e1e4e8;">今日</th>
                </tr>
            </thead>
            <tbody>
    """
    
    for i, p in enumerate(projects, 1):
        html += f"""
                <tr>
                    <td style="padding: 10px; border: 1px solid #e1e4e8;">{i}</td>
                    <td style="padding: 10px; border: 1px solid #e1e4e8;">
                        <a href="{p['url']}" style="color: #0366d6; text-decoration: none; font-weight: bold;">
                            {p['repo']}
                        </a>
                    </td>
                    <td style="padding: 10px; border: 1px solid #e1e4e8; font-size: 13px; color: #586069;">
                        {p['desc'][:80]}{'...' if len(p['desc']) > 80 else ''}
                    </td>
                    <td style="padding: 10px; border: 1px solid #e1e4e8; text-align: center;">{p['lang']}</td>
                    <td style="padding: 10px; border: 1px solid #e1e4e8; text-align: center;">⭐ {p['stars']}</td>
                    <td style="padding: 10px; border: 1px solid #e1e4e8; text-align: center; color: #28a745;">+{p['today']}</td>
                </tr>
        """
    
    html += """
            </tbody>
        </table>
        <p style="color: #586069; font-size: 12px; margin-top: 20px; text-align: center;">
            由 GitHub Actions 自动生成 | 每日北京时间 09:00 推送
        </p>
    </body>
    </html>
    """
    
    return html

def send_email(subject, html_content):
    """发送邮件"""
    sender = os.environ.get("EMAIL_SENDER")
    password = os.environ.get("EMAIL_PASSWORD")
    receiver = os.environ.get("EMAIL_RECEIVERS")
    
    if not all([sender, password, receiver]):
        print("邮箱配置不完整，跳过发送")
        return False
    
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = receiver
    
    html_part = MIMEText(html_content, "html", "utf-8")
    msg.attach(html_part)
    
    try:
        # QQ邮箱 SMTP
        server = smtplib.SMTP_SSL("smtp.qq.com", 465)
        server.login(sender, password)
        server.sendmail(sender, [receiver], msg.as_string())
        server.quit()
        print(f"邮件已发送至 {receiver}")
        return True
    except Exception as e:
        print(f"发送失败: {e}")
        return False

def main():
    print("开始抓取 GitHub Trending...")
    
    # 抓取全部语言的热门项目
    projects = fetch_trending(language="", since="daily")
    
    if not projects:
        print("未抓取到项目")
        return
    
    print(f"抓取到 {len(projects)} 个项目")
    
    # 格式化邮件
    date_str = datetime.now().strftime("%Y-%m-%d")
    subject = f"🔥 GitHub 每日热门项目 - {date_str}"
    html_content = format_email(projects)
    
    # 发送邮件
    send_email(subject, html_content)

if __name__ == "__main__":
    main()
