# ONI AI — CHƯƠNG TRÌNH THỬ NGHIỆM AI CHƠI OXYGEN NOT INCLUDED

Agent Python chạy **một chu kỳ rồi thoát**: đọc colony → Groq đề xuất tác vụ → Jev chọn ID → kiểm tra → preview → thực hiện nếu được phép → đọc lại và xác minh → lưu trạng thái và JSONL.

## Chạy nhanh trên máy này

```powershell
Set-Location D:\ONI-AI
.\.venv\Scripts\python.exe -X utf8 test_oni_connection.py
.\.venv\Scripts\python.exe -X utf8 test_ai.py
.\.venv\Scripts\python.exe -X utf8 -m agent.main --mock
.\.venv\Scripts\python.exe -m pytest -q
```

Mở ONI qua Steam, nạp colony và tạm dừng thủ công trước khi kiểm tra. Các lệnh trên không gửi lệnh điều khiển game. `--mock` chỉ giả lập AI; MCP vẫn kết nối thật. Không có game thì chạy unit tests và `test_ai.py`.

## Python và cài đặt

Đã kiểm thử bằng CPython 3.14.3 Windows trong `.venv`. Python 3.11.7 sẵn có là MSYS2 UCRT, sử dụng wheel tag `mingw_x86_64_ucrt`, không nhận wheel `win_amd64` của các dependency native. Môi trường thăm dò đó nằm ở `.venv-msys`, không được dùng. Không tìm thấy bản CPython Windows 3.11/3.12 trong các vị trí đã kiểm tra.

Nếu cần tạo lại môi trường trên máy này:

```powershell
& C:\Users\PC\AppData\Local\Python\pythoncore-3.14-64\python.exe -m venv .venv
.\.venv\Scripts\python.exe -m pip --isolated install --no-cache-dir -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

`requirements.txt` khóa cả dependency trực tiếp và gián tiếp đã kiểm thử. Không cài package vào Python hệ thống. `--no-cache-dir` tránh tình trạng pip bị treo đã gặp trong lần thiết lập này; chưa xác định chắc nguyên nhân cache.

## Cấu hình AI

Sao chép `.env.example` thành `.env` nếu chưa có file đó, sau đó điền khóa bằng trình soạn thảo cục bộ. Không đưa khóa vào lệnh shell, log hoặc Git. `.env` đã được bỏ qua trong `.gitignore`.

- `GROQ_API_KEY`: khóa Groq; `GROQ_MODEL`: model hỗ trợ strict structured outputs trên Groq, mặc định `openai/gpt-oss-20b`. Tiền tố `openai/` là tên model trên Groq, không phải endpoint OpenAI. Quyền truy cập cần kiểm tra với tài khoản của bạn.
- `AI_GATEWAY_API_KEY`: khóa Vercel AI Gateway; `JEV_MODEL=typesafe-ai/jev`. `TYPESAFE_API_KEY` cũ không còn được sử dụng. Lỗi quyền truy cập/model được trả ra, không tự đổi model hoặc âm thầm giả lập khi API thật lỗi.
- Thiếu khóa của adapter nào thì riêng adapter đó dùng mock. `MOCK_AI=true` hoặc `--mock` buộc cả hai giả lập.
- Khi bật API thật, trạng thái colony đã chuẩn hóa và danh sách ứng viên được gửi tới nhà cung cấp tương ứng. Không gửi file save.

Kiểm tra từng dịch vụ, không truy cập game, có thể phát sinh phí:

```powershell
.\.venv\Scripts\python.exe -X utf8 test_ai.py --live groq
.\.venv\Scripts\python.exe -X utf8 test_ai.py --live jev
.\.venv\Scripts\python.exe -X utf8 test_ai.py --live both
```

Groq dùng SDK `openai` hiện có qua endpoint cố định `https://api.groq.com/openai/v1`, gọi `chat.completions.parse(response_format=Proposal)` và kiểm tra Pydantic. Không cần cài thêm dependency. `OPENAI_API_KEY`/`OPENAI_MODEL` cũ không còn được planner sử dụng: thêm `GROQ_API_KEY`/`GROQ_MODEL` vào `.env` cục bộ. Model chỉ trả `id`, `action`, `reason`; không có chỗ để tự tạo tọa độ, building ID, tên tool hoặc tham số thực thi. Jev dùng `TypeSafeClient.system_one` với `Choice` qua `https://ai-gateway.vercel.sh/typesafe`; Vercel nhận khóa Gateway và model `typesafe-ai/jev`. Chỉ chấp nhận ID trong ứng viên. Confidence/probabilities chỉ lấy từ API thật; SDK này không cung cấp reasoning dạng văn bản nên không tạo trường reasoning giả.

## MCP và protocol

SDK `mcp==2.3.0` dùng `streamable_http_client`, trả đúng hai stream, và các thuộc tính Python `server_info`, `protocol_version`, `input_schema`. `ClientSession.initialize()` của phiên bản này chủ động thương lượng `2025-11-25`; không cần monkey patch, hạ SDK hay sửa OniMcp.

Đã kiểm chứng trực tiếp:

| Protocol | Cách kết nối | Tool surface |
|---|---|---|
| `2025-11-25` | initialize + session | 7 tools đầy đủ |
| `2025-06-18` | initialize + session | 7 tools đầy đủ |
| `2026-07-28` | stateless, header/meta tương ứng | chỉ `benchmark` |

7 tools: `building_control`, `navigation_control`, `game_control`, `orders_control`, `benchmark`, `server_control`, `world_editor`.

Discovery có phân trang và giới hạn 100 trang; lỗi method-not-found `-32601` được báo rõ. Lỗi kết nối, negotiation và các lỗi protocol khác không bị nuốt. Probe ghi traceback đầy đủ vào `logs/mcp_error.txt` nếu thất bại. Kết quả thành công nằm ở `logs/mcp_probe.json`, gồm metadata, schemas, resources, manifest và trạng thái.

## Giới hạn thực thi ban đầu

Chỉ hỗ trợ `observe` (đọc `oni://colony/status`) và `pause` (`game_control`, `domain=speed`, `action=pause`). Việc khám phá đầy đủ tools không cấp quyền sử dụng chúng. Dig/build/destroy/world editing, save/load/overwrite, resume và các hành động khác bị loại khỏi schema/allowlist.

Mặc định `DRY_RUN=true`, `ALLOW_GAME_ACTIONS=false`. Quan sát vẫn đọc thật và được đánh dấu Completed khi đọc/xác minh thành công. Pause bị chặn với trạng thái Blocked nhưng có preview. Không gọi tool để tạo preview.

Để cho phép pause trong một thử nghiệm sau này, phải tự tạo/nạp một colony test riêng, có tên riêng biệt, và cấu hình đồng thời:

```dotenv
DRY_RUN=false
ALLOW_GAME_ACTIONS=true
TEST_SAVE_CONFIRMED=true
DEDICATED_TEST_SAVE=<đúng saveName do MCP trả về>
```

Đây là xác nhận của người vận hành rằng colony đang mở là bản test; ứng dụng so sánh `saveName` chứ không xác minh đường dẫn file save. Không đặt tên colony test trùng colony chính. Agent không tự tạo, tải hay ghi save. Sau thử nghiệm khôi phục các cờ an toàn mặc định.

Tham số pause do Python dựng cố định và được kiểm tra với JSON Schema tool hiện tại. Trước gửi lệnh, đọc lại colony, kiểm tra tên/world, cờ an toàn và tình trạng đã pause. Sau lệnh, đọc lại và kiểm tra `isPaused=true`. Không tuyên bố thành công chỉ dựa vào HTTP 200.

`logs/tasks.db` lưu trạng thái `Planned`, `Queued`, `InProgress`, `Completed`, `Blocked`, `Failed`. SQLite đặt khóa chống trùng trước lệnh, theo action + saveName + cycle, kể cả qua lần chạy khác. Lệnh timeout/lỗi không tự gửi lại vì có thể đã thực hiện trên server. Không xóa ledger để retry trước khi kiểm tra trạng thái game. Một pause mới trong cùng cycle cũng bị chặn theo chính sách bảo thủ này.

`logs/agent.jsonl` ghi mode, state, preview, lựa chọn và kết quả; khóa cấu hình được che trong log. Không chạy vòng lặp tự trị vô hạn. Timeout HTTP/API hữu hạn và mỗi lần chạy agent có giới hạn 180 giây.

## Kiểm thử

```powershell
.\.venv\Scripts\python.exe -m pytest -q
$env:RUN_ONI_INTEGRATION='1'
.\.venv\Scripts\python.exe -X utf8 -m pytest -q --junitxml=logs/test-results.xml
Remove-Item Env:RUN_ONI_INTEGRATION
```

Live tests chỉ initialize/discovery/read và đóng session MCP; không gọi bất kỳ tool điều khiển nào. Unit tests chạy SDK thật với HTTP mock để kiểm tra endpoint/serialization/parsing Groq và Jev, ngoài các test validation/safety/persistence/logging. API có khóa vẫn cần kiểm thử tài khoản thật riêng.

## Nguồn đã đối chiếu

- [Groq structured outputs](https://console.groq.com/docs/structured-outputs)
- [Groq OpenAI compatibility](https://console.groq.com/docs/openai)
- [Vercel: TypeSafe-compatible AI Gateway](https://vercel.com/changelog/ai-gateway-now-supports-typesafe-clients-and-http-api-for-jev)
- [TypeSafe SDK chính thức](https://github.com/typesafe-ai/typesafe-sdk-python)
- [TypeSafe quickstart](https://docs.typesafe.ai/introduction/quickstart)
- `OniMods/mods/OniMcp/README_EN.md`, phần Compatibility and Stability.
- `OniMods/mods/OniMcp/Server/McpHttpServerProtocolTasks.cs` và `McpHttpServerModernProtocol.cs`.
- `OniMods/mods/OniMcp/Tools/Impl/Audit/ToolCatalogManifestTools.cs` và manifest đọc từ server thật.

Xem kết quả thiết lập cụ thể trong `SETUP_REPORT_VI.md`.
