
import requests
from bs4 import BeautifulSoup
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import time
import random
from urllib.parse import quote
from fastapi.middleware.cors import CORSMiddleware

import httpx

app = FastAPI(
    title="百度搜索后端接口",
    description="基于FastAPI的百度关键词搜索接口，支持返回结构化搜索结果",
    version="1.0.0"
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class SearchRequest(BaseModel):
    keyword: str

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.8,zh-TW;q=0.7,zh-HK;q=0.5,en-US;q=0.3,en;q=0.2",
    "Referer": "https://www.baidu.com/"
}

PROXIES = {}

@app.post("/api/search", summary="百度关键词搜索", tags=["搜索接口"])
async def baidu_search(req: SearchRequest):
    keyword = req.keyword.strip()
    if not keyword:
        raise HTTPException(status_code=400, detail="关键词不能为空，请输入有效搜索词")


    encoded_keyword = quote(keyword, encoding="utf-8")
    search_url = f"https://www.baidu.com/s?wd={encoded_keyword}&ie=utf-8&rn=20"

    try:
        time.sleep(random.uniform(1, 3))


        async with httpx.AsyncClient(proxies=PROXIES, timeout=10) as client:
            response = await client.get(
                url=search_url,
                headers=HEADERS,
                follow_redirects=True
            )
        response.encoding = "utf-8"

        soup = BeautifulSoup(response.text, features="html.parser")
        result_boxes = soup.find_all(
            "div",
            class_=["result-op c-container xpath-log new-pmd", "result c-container xpath-log new-pmd"]
        )

        search_results = []
        for box in result_boxes:
            title_tag = box.find("h3")
            link_tag = title_tag.find("a") if title_tag else None
            if not link_tag:
                continue

            desc_tag = box.find("div", class_="c-abstract")
            description = desc_tag.get_text(strip=True) if desc_tag else ""

            search_results.append({
                "title": link_tag.get_text(strip=True),
                "url": link_tag.get("href"),
                "description": description
            })

        return {
            "code": 200,
            "msg": "搜索成功",
            "data": search_results,
            "count": len(search_results),
            "keyword": keyword
        }

    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="请求超时，请检查网络或稍后重试")
    except httpx.ConnectError:
        raise HTTPException(status_code=503, detail="网络连接失败，请检查代理或网络配置")
    except httpx.RequestError as e:
        raise HTTPException(status_code=500, detail=f"请求百度失败：{str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"服务内部错误：{str(e)}")

@app.get("/health", summary="服务健康检查", tags=["基础接口"])
async def health_check():
    return {
        "code": 200,
        "msg": "服务运行正常",

        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
