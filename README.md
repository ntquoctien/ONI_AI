# ONI AI — AI Agent for Oxygen Not Included

ONI AI là dự án thử nghiệm ứng dụng mô hình ngôn ngữ lớn (LLM) vào việc quan sát, phân tích và ra quyết định trong trò chơi mô phỏng sinh tồn Oxygen Not Included.

Dự án được phát triển bằng Python, kết hợp các mô hình AI với Model Context Protocol (MCP) để tương tác trực tiếp với môi trường trò chơi.

## Ý tưởng dự án

Oxygen Not Included là trò chơi mô phỏng quản lý thuộc địa, trong đó người chơi phải duy trì sự sống của các nhân vật, quản lý tài nguyên, xây dựng cơ sở hạ tầng và giải quyết các vấn đề phát sinh trong môi trường.

Sự phức tạp của các hệ thống trong trò chơi tạo ra một môi trường phù hợp để nghiên cứu khả năng quan sát, lập kế hoạch và ra quyết định của AI Agent.

ONI AI được xây dựng dựa trên ý tưởng cho phép AI tiếp nhận dữ liệu trực tiếp từ trò chơi, phân tích trạng thái hiện tại, đề xuất các hành động và lựa chọn hành động phù hợp.

Thay vì cho phép mô hình AI trực tiếp điều khiển trò chơi, hệ thống phân tách quá trình lập kế hoạch, ra quyết định, kiểm tra và thực thi thành các thành phần độc lập.

## Tính năng chính

- **Game State Observation:** Thu thập trạng thái thuộc địa thông qua MCP, bao gồm chu kỳ, số lượng nhân vật, trạng thái mô phỏng và thế giới hiện tại.
- **AI Task Planning:** Sử dụng LLM thông qua Groq để phân tích trạng thái và đề xuất các tác vụ có cấu trúc.
- **AI Decision Making:** Sử dụng mô hình Jev để lựa chọn hành động từ danh sách tác vụ được đề xuất.
- **MCP Integration:** Khám phá các công cụ và tương tác với trò chơi thông qua OniMcp.
- **Safe Action Execution:** Kiểm tra dữ liệu, giới hạn hành động, xem trước lệnh và xác minh trạng thái trò chơi sau khi thực thi.
- **Task Management:** Quản lý vòng đời tác vụ bằng SQLite và ngăn chặn thực thi lệnh trùng lặp.
- **Event Logging:** Ghi lại trạng thái, quyết định và kết quả hoạt động của Agent dưới định dạng JSONL.
- **Mock AI Mode:** Hỗ trợ kiểm thử luồng xử lý mà không cần gọi các dịch vụ AI bên ngoài.

## Công nghệ sử dụng

| Thành phần | Công nghệ |
|---|---|
| Ngôn ngữ lập trình | Python |
| AI Planning | Groq, GPT-OSS-20B |
| AI Decision Making | Jev, TypeSafe SDK, Vercel AI Gateway |
| Giao tiếp với game | Model Context Protocol (MCP), OniMcp |
| Giao thức truyền tải | Streamable HTTP |
| Kiểm tra dữ liệu | Pydantic, JSON Schema |
| Xử lý bất đồng bộ | Asyncio |
| Cơ sở dữ liệu | SQLite |
| Logging | JSONL |
| Kiểm thử | Pytest |

## Trạng thái dự án

ONI AI hiện là một Proof of Concept (PoC) cho kiến trúc AI Agent tương tác với môi trường game.

Phiên bản hiện tại hỗ trợ quan sát trạng thái thuộc địa, đề xuất và lựa chọn tác vụ, kiểm tra tính hợp lệ của hành động và thực thi lệnh tạm dừng trò chơi khi được cấp quyền.

Dự án tập trung nghiên cứu khả năng tích hợp LLM, điều phối tác vụ và kiểm soát hành động trong môi trường mô phỏng phức tạp, hướng tới xây dựng AI Agent có khả năng tự ra quyết định trong trò chơi.

## Acknowledgments

- Oxygen Not Included — Klei Entertainment.
- OniMcp — LIghtJUNction/OniMods.
- Groq, TypeSafe AI và Vercel AI Gateway.
