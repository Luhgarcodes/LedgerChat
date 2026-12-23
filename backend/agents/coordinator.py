from graph.workflow import build_chat_graph




chat_graph = build_chat_graph()

async def answer_customer_question(message:str,access_token:str) -> str:
    result = await chat_graph.ainvoke(
        {
            "message": message,
            "access_token": access_token,
            "route": "unsupported",
            "reply": "",
        }
    )
    reply = result.get("reply", "")
    return reply if isinstance(reply, str) else str(reply)

if __name__ == "__main__":
    import asyncio
    result = asyncio.run(answer_customer_question("I want to know my account balance.", "1234567890"))
    print(result)
