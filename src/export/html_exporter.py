"""Export newsletter as email-ready HTML with inline CSS."""
from datetime import datetime, timezone


INLINE_STYLES = {
    "body": (
        "font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif;"
        "background:#f0f4f8;margin:0;padding:20px;"
    ),
    "wrapper": (
        "max-width:680px;margin:0 auto;background:#ffffff;"
        "border-radius:8px;overflow:hidden;box-shadow:0 2px 8px rgba(0,0,0,0.12);"
    ),
    "header": (
        "background:linear-gradient(135deg,#1e3a5f 0%,#2563eb 100%);"
        "padding:36px 32px 28px;color:#ffffff;"
    ),
    "brand": "font-size:11px;letter-spacing:2px;text-transform:uppercase;opacity:0.75;margin-bottom:8px;",
    "title": "font-size:26px;font-weight:700;margin:0 0 12px;line-height:1.3;",
    "meta": "font-size:12px;opacity:0.8;",
    "section": "padding:28px 32px 0;",
    "section_title": (
        "font-size:15px;font-weight:700;text-transform:uppercase;letter-spacing:1px;"
        "color:#2563eb;border-bottom:2px solid #e2e8f0;padding-bottom:8px;margin:0 0 18px;"
    ),
    "h3": "font-size:17px;font-weight:700;color:#1e293b;margin:0 0 8px;line-height:1.4;",
    "p": "font-size:14px;line-height:1.7;color:#374151;margin:0 0 12px;",
    "blockquote": (
        "border-left:4px solid #2563eb;margin:16px 0;padding:12px 16px;"
        "background:#eff6ff;border-radius:0 6px 6px 0;"
    ),
    "cite": "font-size:12px;color:#2563eb;font-style:normal;display:block;margin-top:6px;",
    "article": "margin-bottom:24px;padding-bottom:24px;border-bottom:1px solid #e2e8f0;",
    "source_link": "color:#2563eb;text-decoration:none;font-size:12px;",
    "exec_ul": "margin:0;padding:0 0 0 18px;",
    "exec_li": "font-size:14px;line-height:1.8;color:#374151;margin-bottom:4px;",
    "highlight_ol": "margin:0;padding:0 0 0 20px;",
    "highlight_li": "font-size:14px;line-height:1.8;color:#374151;margin-bottom:8px;",
    "analysis_note": (
        "font-size:11px;color:#64748b;background:#f8fafc;padding:8px 12px;"
        "border-radius:4px;margin-bottom:16px;font-style:italic;"
    ),
    "spotlight_card": (
        "background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;"
        "padding:16px;margin-bottom:16px;"
    ),
    "spotlight_name": "font-size:16px;font-weight:700;color:#1e293b;margin:0 0 8px;",
    "chart_img": "max-width:100%;height:auto;border-radius:6px;border:1px solid #e2e8f0;",
    "figcaption": "font-size:12px;color:#64748b;margin-top:8px;line-height:1.5;",
    "ref_ol": "padding-left:20px;",
    "ref_li": "font-size:12px;line-height:1.8;color:#64748b;margin-bottom:4px;",
    "footer": (
        "background:#1e293b;color:#94a3b8;padding:24px 32px;"
        "font-size:12px;line-height:1.6;margin-top:32px;"
    ),
}


def _wrap_section(title: str, content: str, section_type: str = "") -> str:
    st = INLINE_STYLES
    return (
        f'<div style="{st["section"]}">'
        f'<h2 style="{st["section_title"]}">{title}</h2>'
        f'{content}'
        f'</div>'
    )


def _inline_html_fixes(html: str) -> str:
    """Apply inline styles to HTML elements for email compatibility."""
    from re import sub
    st = INLINE_STYLES
    replacements = [
        ('<h3 ', f'<h3 style="{st["h3"]}" '),
        ('<p ', f'<p style="{st["p"]}" '),
        ('<p>', f'<p style="{st["p"]}">'),
        ('<blockquote ', f'<blockquote style="{st["blockquote"]}" '),
        ('<blockquote>', f'<blockquote style="{st["blockquote"]}">'),
        ('<cite>', f'<cite style="{st["cite"]}">'),
        ('<article ', f'<article style="{st["article"]}" '),
        ('<article>', f'<article style="{st["article"]}">'),
        ('<a href=', f'<a style="{st["source_link"]}" href='),
        ('class="source-link"', f'style="{st["source_link"]}"'),
        ('class="exec-bullets"', f'style="{st["exec_ul"]}"'),
        ('class="highlights-list"', f'style="{st["highlight_ol"]}"'),
        ('class="spotlight-card"', f'style="{st["spotlight_card"]}"'),
        ('<h3 class="spotlight-name"', f'<h3 style="{st["spotlight_name"]}"'),
        ('<img ', f'<img style="{st["chart_img"]}" '),
        ('<figcaption>', f'<figcaption style="{st["figcaption"]}">'),
        ('class="analysis-label"', f'style="{st["analysis_note"]}"'),
        ('class="references-list"', f'style="{st["ref_ol"]}"'),
    ]
    for old, new in replacements:
        html = html.replace(old, new)
    return html


def export_html(job: dict) -> str:
    """
    Render the newsletter as a self-contained email-ready HTML document.
    Returns the HTML string.
    """
    st = INLINE_STYLES
    topic = job.get("topic", "Newsletter")
    issue_date = datetime.now(timezone.utc).strftime("%B %d, %Y")
    sections = job.get("sections", [])

    body_parts = []

    for section in sections:
        sid = section.get("id", "")
        title = section.get("title", "")
        content = section.get("html_content", "")
        inlined = _inline_html_fixes(content)

        if sid == "header":
            body_parts.append(
                f'<div style="{st["header"]}">'
                f'<div style="{st["brand"]}">AI Newsletter Creator</div>'
                f'<h1 style="{st["title"]}">{topic} — Insights</h1>'
                f'<div style="{st["meta"]}">{issue_date}</div>'
                f"</div>"
            )
        elif sid == "references":
            body_parts.append(_wrap_section(title, inlined))
        else:
            body_parts.append(_wrap_section(title, inlined))

    footer = (
        f'<div style="{st["footer"]}">'
        f"<p style=\"margin:0 0 4px;\">This newsletter was generated with AI assistance and reviewed by the author.</p>"
        f"<p style=\"margin:0;\">AI-generated analysis sections should be verified before publishing.</p>"
        f"</div>"
    )

    html = (
        f"<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n"
        f'<meta charset="UTF-8"/>\n'
        f'<meta name="viewport" content="width=device-width,initial-scale=1"/>\n'
        f'<title>{topic} — Newsletter</title>\n'
        f"</head>\n"
        f'<body style="{st["body"]}">\n'
        f'<div style="{st["wrapper"]}">\n'
        + "\n".join(body_parts)
        + f"\n{footer}\n</div>\n</body>\n</html>"
    )
    return html
