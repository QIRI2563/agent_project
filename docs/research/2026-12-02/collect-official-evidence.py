"""Read public official pages for the market study; no authenticated requests."""
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
import json
import re
import urllib.request


URLS = [
    ("photoroom", "https://www.photoroom.com/"),
    ("photoroom-api", "https://www.photoroom.com/api"),
    ("flair", "https://flair.ai/"),
    ("pebblely", "https://pebblely.com/"),
    ("creatify", "https://creatify.ai/"),
    ("arcads", "https://www.arcads.ai/"),
    ("heygen", "https://www.heygen.com/"),
    ("canva", "https://www.canva.com/ai-image-generator/"),
    ("meitu", "https://design.meitu.com/"),
    ("gaoding", "https://www.gaoding.com/"),
    ("duiyou", "https://d.design/"),
    ("amazon-creative", "https://advertising.amazon.com/solutions/products/creative-studio"),
    ("tiktok-symphony", "https://ads.tiktok.com/business/en/solutions/symphony"),
    ("wan-api", "https://help.aliyun.com/zh/model-studio/wan-image-generation-api-reference"),
    ("runway-api", "https://docs.dev.runwayml.com/guides/using-the-api/"),
    ("veo-api", "https://cloud.google.com/vertex-ai/generative-ai/docs/model-reference/veo-video-generation"),
    ("firefly-api", "https://developer.adobe.com/firefly-services/docs/firefly-api/"),
    ("photoroom-api-pricing", "https://www.photoroom.com/api/pricing"),
    ("photoroom-uncertainty", "https://docs.photoroom.com/image-editing-api-plus-plan/uncertainty-score"),
    ("runway-pricing", "https://docs.dev.runwayml.com/guides/pricing/"),
    ("shopify-media", "https://help.shopify.com/en/manual/products/product-media/product-media-types"),
    ("wan-pricing", "https://help.aliyun.com/zh/model-studio/model-pricing"),
    ("volc-models", "https://www.volcengine.com/product/doubao"),
    ("kling", "https://klingai.com/"),
    ("cac-label-rules", "https://www.cac.gov.cn/2025-03/14/c_1743654684782215.htm"),
    ("tiktok-product-ai", "https://seller-us.tiktok.com/university/essay?knowledge_id=5892224899909383&lang=en"),
]


class TextParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.skip = 0
        self.parts = []
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "svg", "noscript"):
            self.skip += 1
        if tag == "a":
            href = dict(attrs).get("href", "")
            if any(term in href.lower() for term in ("api", "pricing", "video", "batch", "product", "commerce")):
                self.links.append(href)
        if tag in ("p", "div", "h1", "h2", "h3", "li", "br"):
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "svg", "noscript") and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def fetch(item):
    label, url = item
    result = {"id": label, "requested_url": url, "accessed": "2026-12-02"}
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(request, timeout=35) as response:
            html = response.read(4_000_000).decode("utf-8", errors="replace")
            result.update(status=response.status, url=response.url)
        parser = TextParser()
        parser.feed(html)
        text = "".join(parser.parts)
        text = re.sub(r"[\t\r ]+", " ", text)
        text = re.sub(r"\n\s*\n+", "\n", text).strip()
        result.update(text=text, relevant_links=sorted(set(parser.links))[:100])
    except Exception as error:
        result["error"] = str(error)
    return result


if __name__ == "__main__":
    target = Path(__file__).parent / "evidence"
    target.mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=8) as pool:
        existing = [item for item in URLS if not (target / (item[0] + ".json")).exists()]
        for result in pool.map(fetch, existing):
            (target / (result["id"] + ".json")).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
            print(json.dumps({key: value for key, value in result.items() if key != "text" and key != "relevant_links"}, ensure_ascii=True), flush=True)
