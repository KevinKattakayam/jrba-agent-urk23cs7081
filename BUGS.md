# Bug Fix Summary

AI helped me understand the possible causes of the bugs. I reproduced each bug using a regression test, applied the correction, verified the result and committed each fix separately.

| # | Function | What goes wrong | Cause in the code | Fix | How I found it |
|---|---|---|---|---|---|
| 1 | `parse_tool_call` | Nested JSON causes a JSONDecodeError. | `text.find("}")` finds the first closing brace instead of the end of the complete JSON object. | Used `json.JSONDecoder().raw_decode()` to parse the complete object. | I tested a tool call containing nested arguments and reproduced the JSONDecodeError. |
| 2 | `trim_history` | The system message is lost when conversation history is shortened. | The list slice keeps only the newest messages without preserving the first message. | Preserved the system message and selected the newest remaining messages within the limit. | My test expected S, m7, m8 and m9, but received m6, m7, m8 and m9. |
| 3 | `should_stop` | A response without tool_calls raises a KeyError. | The code accesses `response["tool_calls"]` directly. | Replaced the direct lookup with `response.get("tool_calls")`. | I tested a response containing only content and observed a KeyError. |
| 4 | `should_stop` | The function does not stop when the maximum step limit is reached. | The condition uses `>` instead of `>=`. | Changed the comparison to `step >= max_steps`. | I tested step 6 with a maximum of 6 steps and received False instead of True. |
| 5 | `is_repeated_call` | Calls with different arguments are incorrectly treated as repeated calls. | The function compares only the tool names. | Compared both the tool names and their arguments. | I tested two get_order calls with different order IDs and received True instead of False. |
| 6 | `estimate_tokens` | The estimated token count is rounded down instead of up. | Integer division using `len(text) // 4` discards the remainder. | Changed the formula to `(len(text) + 3) // 4`. | I tested a one-character string and received 0 instead of 1. |

## Verification

All six regression tests failed before their respective corrections and passed afterward. Each bug fix was recorded in a separate commit starting with `Fix:`.

The expanded test suite passed all 21 tests locally.
