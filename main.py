import requests
import json
from datetime import datetime, timedelta, UTC, timezone
from dotenv import load_dotenv
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

from langchain.agents import create_agent
from langchain_openai import ChatOpenAI

import os

load_dotenv()

bot_token = os.getenv("SLACK_BOT_TOKEN")
app_token = os.getenv("SLACK_APP_TOKEN")

if not bot_token or not app_token:
    raise ValueError("SLACK_BOT_TOKEN and SLACK_APP_TOKEN must be set")

def search_hackernews_recent(topic, days=7, hits=10):
    # Calculate the timestamp (Hacker News uses Unix time)
    timestamp = int((datetime.now(tz=timezone.utc) - timedelta(days=days)).timestamp())
    
    url = "https://hn.algolia.com/api/v1/search_by_date"
    params = {
        "query": topic,
        "tags": "story",
        "numericFilters": f"created_at_i>{timestamp}",
        "hitsPerPage": hits
    }

    response = requests.get(url, params=params)
    data = response.json()

    # print(json.dumps(data, indent=2))

    if not data["hits"]:
        print("No results found.")
        return "No results found."

    news = "Here is the latest news about AI:\n\n"

    for i, item in enumerate(data["hits"], start=1):
        created_at = item.get("created_at_i")
        date = datetime.fromtimestamp(created_at, tz=UTC).strftime("%Y-%m-%d %H:%M") if created_at else "Unknown date"
        
        external_url = item.get("url")
        if external_url:
            news += f"{i}. {item['title']}\n"
            news += f"   🗓️ {date}\n"
            news += f"   🔗 {external_url}\n\n"
        else:
            news += f"{i}. {item['title']} (no external link)\n"
            news += f"   🗓️ {date}\n\n"

    model = ChatOpenAI(model="gpt-4o-mini") 
    agent = create_agent(model, tools=[])
    prompt= "You are a helpful assistant, translate this to Korean without changing the format of the texts."
    response = agent.invoke({"messages": [{"role": "user", "content": prompt + "\n" + news}]})
    text = response["messages"][-1].content

    news+= ("-" * 60) + "\nAI에 대한 최신 뉴스는 다음과 같습니다:"
    news+= "\n\n" + text

    return news

app = App(token=bot_token)

@app.event("app_mention")
def handle_hello(body, say):
    print("app_mention event received")

    #Call News
    news = search_hackernews_recent("AI", days=7, hits=3)
    event = body.get("event", {})  # Extract event from body
    thread_ts = event.get("thread_ts", event.get("ts"))
    
    say(text=news, thread_ts=thread_ts)

if __name__ == "__main__":
    handler = SocketModeHandler(app, app_token)
    print("Starting bot...")
    handler.start()

