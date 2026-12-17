import asyncio
import json
from mcp import Client
from server import mcp


async def main() -> None:
    # Passing `mcp` directly runs the full MCP protocol in RAM (0 ms, no subprocess)
    async with Client(mcp) as client:
        # 1. Tool Discovery
        tools_resp = await client.list_tools()
        tool_names = [t.name for t in tools_resp.tools]
        print("1. Discovered tools:", tool_names)
        assert "add" in tool_names and "divide" in tool_names

        # 2. Valid Tool Calls
        add_res = await client.call_tool("add", {"a": 12, "b": 8})
        print("2. add(12, 8) ->", add_res.structured_content)
        assert not add_res.is_error
        assert add_res.structured_content["result"] == 20.0

        pow_res = await client.call_tool("power", {"base": 2, "exponent": 10})
        print("   power(2, 10) ->", pow_res.structured_content)
        assert pow_res.structured_content["result"] == 1024.0

        # 3. ToolError Handling (division by zero returns is_error=True, not a crash)
        err_res = await client.call_tool("divide", {"numerator": 10, "denominator": 0})
        print("3. divide(10, 0) error ->", err_res.is_error, "|", err_res.content[0].text)
        assert err_res.is_error is True
        assert "Cannot divide by zero" in err_res.content[0].text

        # 4. Static Resource (calc://constants) & Live Resource (calc://history)
        const_res = await client.read_resource("calc://constants")
        constants = json.loads(const_res.contents[0].text)
        print("4. Constants pi ->", round(constants["pi"], 5))
        assert round(constants["pi"], 2) == 3.14

        hist_res = await client.read_resource("calc://history")
        hist_data = json.loads(hist_res.contents[0].text)
        print("   Total history entries ->", hist_data["count"])
        assert hist_data["count"] == 2

        # 5. Dynamic Resource Template (calc://history/last/{count})
        recent_res = await client.read_resource("calc://history/last/1")
        recent_data = json.loads(recent_res.contents[0].text)
        print("5. Last 1 calculation ->", recent_data["entries"][0]["expression"])
        assert len(recent_data["entries"]) == 1
        assert recent_data["entries"][0]["result"] == 1024.0

        # 6. Prompt Template (solve_word_problem)
        prompt_res = await client.get_prompt(
            "solve_word_problem",
            {"problem": "A shirt costs 1200 with a 15% discount."},
        )
        prompt_text = prompt_res.messages[0].content.text
        print("6. Rendered prompt preview ->", prompt_text.splitlines()[0])
        assert "1200" in prompt_text

        # 7. Destructive Tool (clear_history)
        clear_res = await client.call_tool("clear_history", {})
        print("7. clear_history() ->", clear_res.structured_content)
        assert clear_res.structured_content["cleared_entries"] == 2

        print("\nALL MCP PROTOCOL CHECKS PASSED!")


if __name__ == "__main__":
    asyncio.run(main())