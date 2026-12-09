# ONI AI — AI Agent for Oxygen Not Included


ONI AI là dự án thử nghiệm ứng dụng mô hình ngôn ngữ lớn (LLM) vào việc quan sát, phân tích và ra quyết định trong trò chơi mô phỏng sinh tồn Oxygen Not Included.

Dự án được phát triển bằng Python, kết hợp các mô hình AI với Model Context Protocol (MCP) để tương tác trực tiếp với môi trường trò chơi.

## Ý tưởng dự án

Oxygen Not Included là trò chơi mô phỏng quản lý thuộc địa, trong đó người chơi phải duy trì sự sống của các nhân vật, quản lý tài nguyên, xây dựng cơ sở hạ tầng và giải quyết các vấn đề phát sinh trong môi trường.

Sự phức tạp của trò chơi tạo ra một môi trường phù hợp để nghiên cứu khả năng quan sát, lập kế hoạch và ra quyết định của AI Agent.

ONI AI tiếp nhận dữ liệu trực tiếp từ trò chơi, phân tích trạng thái hiện tại, đề xuất các hành động và lựa chọn hành động phù hợp. Thay vì cho phép AI trực tiếp điều khiển trò chơi, hệ thống phân tách quá trình lập kế hoạch, ra quyết định, kiểm tra và thực thi thành các thành phần độc lập.

## Nguyên lý hoạt động

<img width="1000" height="1696" alt="mermaid-diagram (3)" src="https://github.com/user-attachments/assets/10a3abaf-de62-45a2-a267-518071714f9a" />


## Tính năng chính

- **Game State Observation:** Thu thập trạng thái thuộc địa qua MCP, bao gồm chu kỳ, số lượng nhân vật, trạng thái mô phỏng và thế giới hiện tại.
- **AI Task Planning:** Sử dụng LLM thông qua Groq để phân tích trạng thái và đề xuất các tác vụ có cấu trúc.
- **AI Decision Making:** Sử dụng Jev để lựa chọn hành động từ danh sách tác vụ được đề xuất.
- **MCP Integration:** Khám phá các công cụ và tương tác với trò chơi qua OniMcp.
- **Safe Action Execution:** Kiểm tra dữ liệu, giới hạn hành động, xem trước lệnh và xác minh trạng thái sau khi thực thi.
- **Task Management:** Quản lý vòng đời tác vụ bằng SQLite và ngăn chặn thực thi lệnh trùng lặp.
- **Event Logging:** Ghi lại trạng thái, quyết định và kết quả hoạt động dưới định dạng JSONL.
- **Mock AI Mode:** Kiểm thử luồng xử lý mà không cần gọi các dịch vụ AI bên ngoài.

## Công nghệ sử dụng

| Thành phần | Công nghệ |
|---|---|
| Ngôn ngữ lập trình | Python |
| AI Planning | Groq, GPT-OSS-20B (model mặc định) |
| AI Decision Making | Jev, TypeSafe SDK, Vercel AI Gateway |
| Giao tiếp với game | Model Context Protocol (MCP), OniMcp |
| Giao thức truyền tải | Streamable HTTP |
| Kiểm tra dữ liệu | Pydantic, JSON Schema |
| Xử lý bất đồng bộ | Asyncio |
| Cơ sở dữ liệu | SQLite |
| Logging | JSONL |
| Kiểm thử | Pytest |

## Trạng thái dự án

ONI AI hiện là một Proof of Concept (PoC) cho kiến trúc AI Agent tương tác với môi trường game. Mỗi lần chạy thực hiện một chu kỳ quan sát, ra quyết định và xác minh. Agent hỗ trợ đọc trạng thái thuộc địa và tạm dừng trò chơi khi được cấp quyền trên bản lưu thử nghiệm; chế độ mặc định không cho phép thay đổi trạng thái game. Dự án chưa phải hệ thống tự chơi hoàn chỉnh và chưa triển khai huấn luyện reinforcement learning.

## Acknowledgments

- Oxygen Not Included — Klei Entertainment.
- [OniMcp / OniMods](https://github.com/LIghtJUNction/OniMods) — LIghtJUNction.
- [Groq](https://groq.com/), [TypeSafe SDK](https://github.com/typesafe-ai/typesafe-sdk-python) và Vercel AI Gateway.

# ONI AI — AI Agent for Oxygen Not Included


ONI AI is an experimental AI agent designed to observe, analyze, and make decisions in Oxygen Not Included, a colony survival simulation game.

Built with Python, the project combines large language models with the Model Context Protocol (MCP) to interact with the game environment.

## Project Overview

Oxygen Not Included requires players to manage a colony, maintain life support, allocate resources, and respond to changes in a complex simulation. These interconnected systems make the game an interesting environment for exploring AI planning and decision-making.

ONI AI reads game state directly, proposes candidate tasks, and selects an appropriate action. Rather than giving an AI model unrestricted control, the project separates planning, decision-making, validation, and execution into independent components. Game commands are constructed and validated by the application, not generated freely by the models.

## How It Works

<img width="898" height="1696" alt="mermaid-diagram (4)" src="https://github.com/user-attachments/assets/a4dd7008-656c-4767-bc98-543babd67e14" />


## Key Features

- **Game State Observation:** Read colony information through MCP, including cycle, duplicant count, simulation status, and active world.
- **AI Task Planning:** Use an LLM through Groq to generate structured candidate tasks.
- **AI Decision Making:** Use Jev to select a valid candidate from the proposed tasks.
- **MCP Integration:** Discover game tools and communicate with Oxygen Not Included through OniMcp.
- **Safe Action Execution:** Validate commands, restrict permitted actions, preview requests, and verify game state after execution.
- **Task Management:** Track task lifecycle and prevent duplicate commands using SQLite.
- **Event Logging:** Record observations, decisions, and execution outcomes in JSONL format.
- **Mock AI Mode:** Test the agent workflow without calling external AI services.

## Technologies

| Category | Technologies |
|---|---|
| Programming Language | Python |
| AI Planning | Groq, GPT-OSS-20B (default model) |
| AI Decision Making | Jev, TypeSafe SDK, Vercel AI Gateway |
| Game Integration | Model Context Protocol (MCP), OniMcp |
| Transport | Streamable HTTP |
| Data Validation | Pydantic, JSON Schema |
| Asynchronous Processing | Asyncio |
| Database | SQLite |
| Logging | JSONL |
| Testing | Pytest |

## Project Status

ONI AI is currently a proof of concept for an LLM-based game agent. Each run performs one observation, decision, and verification cycle. The current implementation supports read-only colony observation and pausing the simulation when explicitly authorized on a dedicated test save. Game-state changes are disabled by default.

The project is not yet a fully autonomous gameplay system and does not currently implement reinforcement learning training.

## Acknowledgments

- Oxygen Not Included — Klei Entertainment.
- [OniMcp / OniMods](https://github.com/LIghtJUNction/OniMods) — LIghtJUNction.
- [Groq](https://groq.com/), [TypeSafe SDK](https://github.com/typesafe-ai/typesafe-sdk-python), and Vercel AI Gateway.

