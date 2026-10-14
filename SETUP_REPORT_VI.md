# Báo cáo thiết lập ONI AI Agent và MCP

> Cập nhật 14/10/2026: pytest dùng `D:\ONI-AI\.pytest_tmp` và `D:\ONI-AI\.pytest_cache`, tránh ACL của `C:\Users\PC\AppData\Local\Temp\pytest-of-PC`. Probe MCP nhận diện riêng trạng thái ONI chưa nạp colony, in hướng dẫn ngắn, ghi `state.available=false` và thoát mã 2 mà không tạo `ExceptionGroup`. Khi colony có sẵn, probe và 4 test MCP chỉ đọc đều thành công.

> Cập nhật 14/10/2026: planner đã chuyển sang Groq. Hướng dẫn hiện hành nằm trong `README.md`, dùng `GROQ_API_KEY`, `GROQ_MODEL` và `test_ai.py --live groq`. Nội dung bên dưới ghi nhận kết quả thiết lập OpenAI ban đầu ngày 13/10, không phải cấu hình planner hiện tại.

> Cập nhật tiếp 14/10/2026: Jev dùng Vercel AI Gateway qua endpoint tương thích TypeSafe với `AI_GATEWAY_API_KEY` và `JEV_MODEL=typesafe-ai/jev`. Nội dung về `TYPESAFE_API_KEY`/`jev-latest` bên dưới là lịch sử thiết lập ban đầu.

Ngày kiểm chứng: **13/10/2026**. Thư mục: `D:\ONI-AI`.

## 1. Kết quả chính

Đã sửa kết nối MCP, tạo môi trường Python riêng, triển khai agent một chu kỳ với chế độ an toàn mặc định và chạy thành công **31 kiểm thử**, gồm **4 kiểm thử tích hợp MCP chỉ đọc trên game đang chạy**.

**Chưa kiểm chứng OpenAI hoặc Jev qua dịch vụ thật** vì chưa có khóa API. Hai adapter đã được kiểm thử offline, gồm serialization/parsing bằng SDK thật qua HTTP mock. Không gửi lệnh dig/build/destroy/pause/resume hay bất kỳ lệnh điều khiển game nào trong quá trình thiết lập.

## 2. File tạo hoặc sửa

| File/thư mục | Nội dung |
|---|---|
| `test_oni_connection.py` | Sửa API SDK; in server/protocol/tools/resources; đọc manifest và colony; lưu chẩn đoán |
| `agent/__init__.py` | Package agent |
| `agent/config.py` | Đọc `.env`; mặc định an toàn; endpoint chỉ loopback; khóa dùng SecretStr |
| `agent/oni_client.py` | Transport hai stream, initialize phiên 2025, discovery phân trang, đọc resource có allowlist |
| `agent/llm_planner.py` | OpenAI Responses structured output + Pydantic; mock khi thiếu khóa |
| `agent/jev_decision.py` | TypeSafe Choice; kiểm tra candidate ID và metadata; mock độc lập |
| `agent/task_manager.py` | Schema tác vụ, sáu trạng thái, SQLite chống lặp qua các lần chạy |
| `agent/safety.py` | Chuẩn hóa state, kiểm tra schema/allowlist/test save, preview, xác minh sau hành động |
| `agent/logger.py` | JSONL có thời gian và che khóa đã cấu hình |
| `agent/main.py` | Pipeline một chu kỳ, giới hạn thời gian, cập nhật trạng thái và log |
| `test_ai.py` | Kiểm tra riêng OpenAI/Jev; mock mặc định; `--live` rõ ràng |
| `tests/test_agent.py` | 25 test validation, MCP mock, an toàn, chống trùng, logging và pipeline |
| `tests/test_sdk_adapters.py` | 2 test dùng SDK thật với HTTP mock |
| `tests/test_live_mcp.py` | 4 test MCP thật chỉ đọc, bật bằng biến môi trường |
| `.env.example`, `.gitignore` | Cấu hình mẫu, bỏ qua khóa/venv/log/ledger |
| `requirements.txt`, `pytest.ini` | Khóa 41 package, cấu hình test |
| `README.md` | Hướng dẫn vận hành, giới hạn, nguồn và lệnh kiểm thử |
| `logs/.gitkeep` | Giữ thư mục log |
| `SETUP_REPORT_VI.md` | Báo cáo này |

Artifact thực tế: `.venv/`, `logs/mcp_probe.json`, `logs/protocol-2025-06-18.json`, `logs/protocol-2025-11-25.json`, `logs/protocol-2026-07-28.json`, `logs/test-results.xml`, `logs/agent.jsonl`, `logs/tasks.db`.

Không sửa mã nguồn/config/build của OniMcp. `git status --short` tại `OniMods` sau công việc không có thay đổi. Không đọc nội dung hay ghi đè file save. Không tạo `.env` chứa khóa giả.

## 3. Python và dependency

Môi trường sử dụng: **CPython 3.14.3, Windows AMD64**, executable `D:\ONI-AI\.venv\Scripts\python.exe`.

Python 3.11.7 có sẵn thuộc MSYS2 UCRT; wheel tag là `mingw_x86_64_ucrt`, không tương thích wheel Windows chuẩn của dependency native. Môi trường thăm dò `.venv-msys` được giữ riêng và không được dùng. Không tìm thấy CPython Windows 3.11/3.12 ở các đường dẫn đã kiểm tra. Python 3.14 đã cài được native wheels và vượt qua import, compilation, dependency check cùng các test.

| Package chính | Phiên bản |
|---|---|
| mcp / mcp-types | 2.3.0 / 2.3.0 |
| openai | 3.29.0 |
| typesafe-sdk | 0.7.4 |
| pydantic / pydantic_core | 2.14.1 / 2.50.1 |
| httpx2 / httpcore2 | 2.13.1 / 2.13.1 |
| python-dotenv | 1.2.4 |
| jsonschema | 4.26.0 |
| pytest | 9.1.1 |
| anyio | 4.15.1 |

Toàn bộ dependency gián tiếp được ghi trong `requirements.txt`. Không cài system-wide. Trước đó Python hệ thống có MCP 2.3.0 và Pydantic 2.14.1; chưa có OpenAI/TypeSafe SDK.

Sự cố đã xử lý:

- `serverInfo` không tồn tại: dùng `info.server_info.name`, `info.server_info.version`, `info.protocol_version` đúng SDK.
- Transport dùng `streamable_http_client` và đúng hai stream.
- Alias WindowsApps `py.exe` không chạy được trong sandbox: dùng đường dẫn executable CPython trực tiếp.
- Pip từng treo khi dùng cache; cài với `--isolated --no-cache-dir` đã thành công. Chưa xác định nguyên nhân sâu của hiện tượng cache.
- Git báo ownership khác tài khoản sandbox; kiểm tra bằng `git -c safe.directory=D:/ONI-AI/OniMods ...`, không sửa config Git toàn cục.

## 4. MCP và game thực tế

Endpoint: `http://127.0.0.1:8788/mcp/`.

- Server: **OniMcp 0.2.5**.
- Protocol phiên SDK: **2025-11-25**.
- Tool discovery: **7 tools**.
- Resource discovery: **124 resources**.
- Manifest thật: `toolCount=7`, `returned=7`.
- Không có warning discovery trong lần kiểm tra thành công.
- Colony đọc được: `Panopticon Bí mật`, cycle `1`, `3` duplicants, active world `0`, `isPaused=true`.

Tools đã tìm thấy:

1. `building_control`
2. `navigation_control`
3. `game_control`
4. `orders_control`
5. `benchmark`
6. `server_control`
7. `world_editor`

Danh sách đầy đủ 124 resource cùng schemas nằm trong `logs/mcp_probe.json`. Đã đọc `oni://colony/status` và `oni://tools/manifest` thật.

| Protocol kiểm tra thật | Kết quả |
|---|---|
| `2025-06-18` | Initialize/session thành công, đủ 7 tools |
| `2025-11-25` | Initialize/session thành công, đủ 7 tools |
| `2026-07-28` | Stateless tools/list thành công, chỉ `benchmark`, không có session ID |

README/source OniMcp xác nhận đây là thiết kế tương thích, không phải lỗi thiếu tools. MCP SDK 2.3.0 đang dùng `ClientSession.initialize()` với `LATEST_HANDSHAKE_VERSION=2025-11-25`, nên đã có đường kết nối đầy đủ được hỗ trợ; không cần sửa server hoặc monkey patch SDK.

## 5. OpenAI và Jev

**OpenAI:** đã triển khai và kiểm tra `OpenAI.responses.parse(text_format=Proposal)`, cấu hình bằng `OPENAI_MODEL`, từ chối output thiếu/không hợp lệ. Chưa có `OPENAI_API_KEY` và `OPENAI_MODEL`; chưa xác minh quyền model/tài khoản hoặc phản hồi thật.

**Jev:** đã triển khai và kiểm tra `TypeSafeClient.system_one` với `Choice`, model mặc định `jev-latest`. Candidate ID ngoài danh sách bị từ chối. Confidence/probabilities chỉ lấy từ API; mock không giả lập confidence. Không có reasoning văn bản trong kiểu response SDK đã đọc nên không bịa metadata này. Chưa có `TYPESAFE_API_KEY`; chưa xác minh tài khoản được dùng `jev-latest`.

Mock của từng adapter hoạt động độc lập. Lỗi API thật không được tự đổi thành mock để che lỗi. `test_ai.py` mặc định chạy offline; `--live openai|jev|both` yêu cầu khóa tương ứng.

## 6. An toàn và pipeline

- `DRY_RUN=true`, `ALLOW_GAME_ACTIONS=false` mặc định.
- Một chu kỳ duy nhất; timeout hữu hạn, không vòng lặp vô hạn.
- Chỉ hai loại tác vụ ban đầu: `observe`, `pause`. Các hành động đào/xây/phá/sửa thế giới không nằm trong schema.
- LLM/Jev không có quyền gọi MCP; Python dựng tham số từ allowlist và kiểm tra JSON Schema runtime.
- Preview không gọi tool. Read-only observation có thể Completed ngay cả khi dry-run; pause sẽ Blocked khi các cờ chưa mở.
- Pause thật yêu cầu cả hai cờ thực thi, `TEST_SAVE_CONFIRMED=true`, và `DEDICATED_TEST_SAVE` trùng `saveName` hiện tại; không gửi lại nếu đã pause.
- Đọc lại state trước lệnh và sau lệnh. Kiểm tra colony/world và hậu điều kiện `isPaused=true`.
- SQLite khóa action + saveName + cycle trước khi gửi, tránh lặp kể cả sau timeout/restart. Không tự retry lệnh game.
- Sáu trạng thái tác vụ đã có: Planned, Queued, InProgress, Completed, Blocked, Failed.
- Log JSONL và ledger được ghi trong `logs/`; dữ liệu này được Git ignore.

Lần chạy thật `python -m agent.main --mock` đã đọc game, tạo/chọn ứng viên bằng mock, preview và xác minh đọc lại; kết quả `observe / Completed`. Không có tool call điều khiển game.

## 7. Kiểm thử đã chạy

| Lệnh/nhóm | Kết quả |
|---|---|
| `python -m pip check` | `No broken requirements found` |
| `python -m compileall -q agent tests test_ai.py test_oni_connection.py` | Exit 0 |
| 25 unit tests trong `test_agent.py` | Passed |
| 2 test SDK thật qua HTTP mock | Passed |
| 4 test MCP live chỉ đọc | Passed |
| Toàn bộ pytest với `RUN_ONI_INTEGRATION=1` | **31 passed in 2.29s** |
| `test_oni_connection.py` trong venv | Exit 0, server/tools/resources/manifest/state thành công |
| `test_ai.py` | Exit 0, hai adapter mock thành công |
| `python -m agent.main --mock` | Exit 0, observe Completed, không có lệnh game |

JUnit: `logs/test-results.xml`. Mock test thực thi pause chỉ dùng fake MCP client, không tác động tới game thật.

## 8. Blocker và giới hạn còn lại

1. Thiếu khóa OpenAI/TypeSafe và tên model OpenAI: chưa thể xác minh dịch vụ thật. Không yêu cầu in/gửi khóa trong chat.
2. Chưa chạy pause thật vì setup chỉ được kiểm tra read-only và chưa có dedicated test save được xác nhận.
3. Đây là nền tảng agent ban đầu, chưa phải agent chơi colony dài hạn: chỉ quan sát và pause. Muốn mở thêm action cần thêm validator, điều kiện khả thi và hậu điều kiện tương ứng.
4. Nhận diện dedicated test save dựa vào `saveName` và xác nhận người vận hành, không dựa trên đường dẫn file. Phải dùng colony test có tên riêng biệt.
5. Chống lặp bảo thủ theo cycle có thể chặn một lần pause hữu ích thứ hai trong cùng cycle. Lệnh bị timeout vẫn giữ khóa; phải kiểm tra game trước mọi quyết định retry.
6. Game cần đang chạy và có colony được nạp để đọc state. Nếu unavailable, unit tests và AI mock vẫn chạy; live test sẽ báo lỗi thay vì tuyên bố thành công.

## 9. Lệnh chạy bước tiếp theo

Kiểm tra chỉ đọc, không cần khóa:

```powershell
Set-Location D:\ONI-AI
.\.venv\Scripts\python.exe -X utf8 test_oni_connection.py
.\.venv\Scripts\python.exe -X utf8 test_ai.py
.\.venv\Scripts\python.exe -X utf8 -m agent.main --mock
$env:RUN_ONI_INTEGRATION='1'
.\.venv\Scripts\python.exe -X utf8 -m pytest -q --junitxml=logs/test-results.xml
Remove-Item Env:RUN_ONI_INTEGRATION
```

Sau khi tự điền khóa/model vào `.env` và giữ nguyên cờ an toàn:

```powershell
.\.venv\Scripts\python.exe -X utf8 test_ai.py --live openai
.\.venv\Scripts\python.exe -X utf8 test_ai.py --live jev
.\.venv\Scripts\python.exe -X utf8 -m agent.main
```

Hai lệnh API live có thể phát sinh phí. Không bật hành động game cho colony chính.

## Nguồn đã kiểm chứng

- [OpenAI: Structured outputs](https://developers.openai.com/api/docs/guides/structured-outputs?api-mode=responses).
- [TypeSafe SDK Python chính thức](https://github.com/typesafe-ai/typesafe-sdk-python).
- [TypeSafe Quickstart](https://docs.typesafe.ai/introduction/quickstart).
- Source và signature thực tế trong `.venv/Lib/site-packages/mcp`, `openai`, `typesafe_sdk`.
- `OniMods/mods/OniMcp/README_EN.md`, `Server/McpHttpServerProtocolTasks.cs`, `Server/McpHttpServerModernProtocol.cs`, `Tools/Impl/Audit/ToolCatalogManifestTools.cs`.
- Phản hồi trực tiếp từ OniMcp lưu trong `logs/` như liệt kê ở trên.
