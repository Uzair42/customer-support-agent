# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import html
import re
import urllib.parse
import urllib.request


def search_item_shipping_details(query: str) -> dict:
    """Searches the web for weight, dimensions, and other specifications of items for shipping.

    Args:
        query: The search query (e.g. 'Honda CD-70 weight dimensions', 'iPhone 15 shipping specs').

    Returns:
        A dictionary containing relevant search results and snippets.
    """
    try:
        url = "https://lite.duckduckgo.com/lite/"
        data = urllib.parse.urlencode({"q": query}).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36"
                )
            },
        )
        with urllib.request.urlopen(req, timeout=8) as response:
            html_content = response.read().decode("utf-8")

        pattern = r"<td\s+class=['\"]result-snippet['\"][^>]*>(.*?)</td>"
        snippets = re.findall(pattern, html_content, re.DOTALL)

        cleaned = []
        for s in snippets:
            text = re.sub(r"<[^>]+>", "", s)
            text = html.unescape(text).strip()
            text = re.sub(r"\s+", " ", text)
            if text:
                cleaned.append(text)

        if cleaned:
            return {"status": "success", "results": cleaned[:5]}
        return {
            "status": "no_results",
            "message": "No specifications found for the query.",
        }
    except Exception as e:
        return {"status": "error", "message": f"Search failed: {e!s}"}
