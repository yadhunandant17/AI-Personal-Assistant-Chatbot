from flask import Flask, render_template, request, jsonify, session
from datetime import datetime, date
from uuid import uuid4

app = Flask(__name__)
app.secret_key = "change-this-to-a-random-secret-key"


def get_tasks():
    return session.get("tasks", [])


def save_tasks(tasks):
    session["tasks"] = tasks
    session.modified = True


# Add reminder information to each task
def add_reminder_info(tasks):
    today = date.today()
    updated_tasks = []

    for task in tasks:
        task_copy = task.copy()
        due_date = task_copy.get("due_date")

        if task_copy.get("completed"):
            task_copy["reminder"] = "Completed"

        elif due_date:
            due = date.fromisoformat(due_date)

            if due < today:
                task_copy["reminder"] = "Overdue"
            elif due == today:
                task_copy["reminder"] = "Due Today"
            else:
                task_copy["reminder"] = "Upcoming"

        else:
            task_copy["reminder"] = "No Due Date"

        updated_tasks.append(task_copy)

    return updated_tasks


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/tasks", methods=["GET"])
def list_tasks():
    tasks = add_reminder_info(get_tasks())
    return jsonify({"tasks": tasks})


@app.route("/tasks", methods=["POST"])
def add_task():
    data = request.get_json(silent=True) or {}

    title = data.get("title", "").strip()
    priority = data.get("priority", "Medium").title()
    due_date = data.get("due_date") or None

    if not title:
        return jsonify({"error": "Please enter a task."}), 400

    if priority not in ["High", "Medium", "Low"]:
        priority = "Medium"

    if due_date:
        try:
            date.fromisoformat(due_date)
        except ValueError:
            return jsonify({"error": "Invalid due date."}), 400

    tasks = get_tasks()

    task = {
        "id": uuid4().hex[:8],
        "title": title,
        "priority": priority,
        "completed": False,
        "due_date": due_date
    }

    tasks.append(task)
    save_tasks(tasks)

    return jsonify({
        "message": "Task added!",
        "task": add_reminder_info([task])[0],
        "tasks": add_reminder_info(tasks)
    }), 201


@app.route("/tasks/<task_id>", methods=["PATCH", "DELETE"])
def manage_task(task_id):
    tasks = get_tasks()

    task = next((t for t in tasks if t["id"] == task_id), None)

    if task is None:
        return jsonify({"error": "Task not found."}), 404

    if request.method == "PATCH":
        data = request.get_json(silent=True) or {}
        task["completed"] = bool(data.get("completed", False))

        save_tasks(tasks)

        return jsonify({
            "message": "Task updated.",
            "tasks": add_reminder_info(tasks)
        })

    tasks = [t for t in tasks if t["id"] != task_id]
    save_tasks(tasks)

    return jsonify({
        "message": "Task deleted.",
        "tasks": add_reminder_info(tasks)
    })


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}

    message = data.get("message", "").strip()
    text = message.lower()

    if not message:
        return jsonify({"reply": "Please type a message."})

    tasks = get_tasks()

    if any(word in text for word in ["hello", "hi", "hey"]):
        reply = "Hello! 👋 I'm your Personal Assistant. How can I help you?"

    elif "help" in text:
        reply = (
            "Here is what I can do:\n"
            "• Say hello\n"
            "• Tell you the date and time\n"
            "• Add a task: add task: revise Python\n"
            "• Show tasks: show tasks\n"
            "• Clear tasks: clear tasks\n"
            "• Give study tips: study tip\n"
            "• Check reminders: show reminders\n"
            "You can also manage priorities, due dates and completion "
            "in the task manager."
        )

    elif "time" in text or "date" in text:
        reply = datetime.now().strftime(
            "Today is %d %B %Y, and the time is %I:%M %p."
        )

    elif text.startswith("add task:"):
        title = message[len("add task:"):].strip()

        if title:
            task = {
                "id": uuid4().hex[:8],
                "title": title,
                "priority": "Medium",
                "completed": False,
                "due_date": None
            }

            tasks.append(task)
            save_tasks(tasks)

            reply = f"✅ Task added: {title} (Medium priority)"
        else:
            reply = "Please write a task after 'add task:'."

    elif text in ["show tasks", "my tasks", "list tasks"]:
        if tasks:
            lines = []

            for i, task in enumerate(add_reminder_info(tasks), 1):
                status = "Completed" if task["completed"] else "Pending"
                due = task.get("due_date") or "Not set"

                lines.append(
                    f"{i}. {task['title']} | "
                    f"{task['priority']} priority | "
                    f"{status} | Due: {due} | "
                    f"{task['reminder']}"
                )

            reply = "📋 Your tasks:\n" + "\n".join(lines)
        else:
            reply = "You have no tasks yet. Try: add task: revise Python"

    elif "show reminders" in text or "reminders" in text:
        reminders = add_reminder_info(tasks)

        if reminders:
            lines = []

            for task in reminders:
                if task["reminder"] in ["Due Today", "Overdue"]:
                    lines.append(
                        f"• {task['title']} - {task['reminder']}"
                    )

            reply = (
                "🔔 Your reminders:\n" + "\n".join(lines)
                if lines else "You have no tasks due today or overdue. 😊"
            )
        else:
            reply = "You have no tasks yet."

    elif text == "clear tasks":
        save_tasks([])
        reply = "Your task list has been cleared."

    elif "study tip" in text:
        reply = (
            "📚 Study tip: Choose one small topic, study for 25 minutes, "
            "take a 5-minute break, and practise what you learned."
        )

    elif "thank" in text:
        reply = "You're welcome! 😊 I'm happy to help."

    elif "bye" in text:
        reply = "Goodbye! Have a productive day. 👋"

    else:
        reply = (
            "I'm still learning! I can answer basic commands. "
            "Type 'help' to see what I can do."
        )

    return jsonify({"reply": reply})


if __name__ == "__main__":
    app.run(debug=True)