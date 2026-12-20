"""
                    Admission Chatbot  (GUI Version)
    CBSE Class XII LOTUS - Computer Science Project (Python + MySQL)
                     BY PRITHVIRAJ BISOYI
"""

import tkinter as tk
import mysql.connector
from datetime import datetime

DB_CONFIG = {
    "host": "localhost",
    "user": "prithvi",
    "password": "Praj@2009",
    "database": "admission_bot"
}

ADMIN_PASSWORD = "Praj@2009"

STOP_WORDS = ["the", "is", "a", "an", "of", "for", "to", "what", "are", "do",
              "i", "me", "my", "you", "can", "how", "in", "on", "and", "there",
              "about", "tell", "please", "it", "be", "will", "your", "us"]

GREETINGS = ["hi", "hello", "hey", "namaste"]

ADMIN_MENU = ("--- ADMIN MENU ---\n"
              "1. View all applications\n"
              "2. Update application status\n"
              "3. Add a new FAQ\n"
              "4. View recent chats\n"
              "5. Back to chatbot")

# global variables to remember where the user is in the conversation
mode = "chat"
apply_step = 0
form_data = []
questions = []
class_list = []
selected_app = []
new_keywords = ""


def run_query(sql, params=(), fetch=True):
    con = mysql.connector.connect(**DB_CONFIG)
    cur = con.cursor()
    cur.execute(sql, params)
    if fetch:
        result = cur.fetchall()
    else:
        con.commit()
        result = cur.lastrowid
    cur.close()
    con.close()
    return result


def log_chat(user_msg, bot_reply):
    run_query("INSERT INTO chat_log (user_msg, bot_reply) VALUES (%s, %s)",
              (user_msg[:255], bot_reply[:255]), fetch=False)


def add_text(text, tag):
    chat_box.config(state="normal")
    chat_box.insert(tk.END, text + "\n\n", tag)
    chat_box.config(state="disabled")
    chat_box.see(tk.END)


def show_user(text):
    add_text("You: " + text, "user")


def show_bot(text):
    add_text("Bot: " + text, "bot")


def set_mode(new_mode):
    global mode
    mode = new_mode
    if new_mode == "admin_login":
        entry.config(show="*")
    else:
        entry.config(show="")


def split_words(text):
    text = text.lower()
    cleaned = ""
    for ch in text:
        if ch.isalnum():
            cleaned += ch
        else:
            cleaned += " "
    return cleaned.split()


def tokenize(text):
    result = []
    for w in split_words(text):
        if w not in STOP_WORDS:
            result.append(w)
    return result


def has_any(words, options):
    for w in words:
        if w in options:
            return True
    return False


def find_answer(message):
    words = tokenize(message)
    best_answer = None
    best_score = 0
    rows = run_query("SELECT keywords, answer FROM faq")
    for keywords, answer in rows:
        keyword_list = keywords.split(",")
        score = 0
        for w in words:
            if w in keyword_list:
                score += 1
        if score > best_score:
            best_answer = answer
            best_score = score
    return best_answer


def valid_name(text):
    return len(text) >= 3 and text.replace(" ", "").isalpha()


def valid_date(text):
    try:
        dob = datetime.strptime(text, "%Y-%m-%d")
        return dob.year >= 2005 and dob <= datetime.now()
    except ValueError:
        return False


def valid_phone(text):
    return text.isdigit() and len(text) == 10


def valid_email(text):
    if " " in text or text.count("@") != 1:
        return False
    user, domain = text.split("@")
    if user == "" or "." not in domain:
        return False
    return not (domain.startswith(".") or domain.endswith("."))


def find_class(text):
    for c in class_list:
        if c.lower() == text.lower():
            return c
    return None


def show_class_info():
    rows = run_query("SELECT class_name, seats_available, annual_fee "
                     "FROM classes ORDER BY class_id")
    text = "Here are the current seats and fees:\n"
    text += "{:<10} {:>10} {:>12}\n".format("Class", "Seats left", "Annual fee")
    for name, seats, fee in rows:
        text += "{:<10} {:>10} {:>12,.2f}\n".format(name, seats, float(fee))
    show_bot(text.rstrip())


def start_application():
    global apply_step, form_data, questions, class_list
    class_list = []
    for row in run_query("SELECT class_name FROM classes ORDER BY class_id"):
        class_list.append(row[0])

    questions = ["Student's full name:",
                 "Date of birth (YYYY-MM-DD):",
                 "Parent's full name:",
                 "Parent's phone number (10 digits):",
                 "Parent's email:",
                 "Class applying for (" + ", ".join(class_list) + "):"]
    apply_step = 0
    form_data = []
    set_mode("apply")
    show_bot("Let us start your application. Type 'cancel' to stop.")
    show_bot(questions[0])


def check_apply_answer(step, value):
    # returns "" when the answer is fine
    if step == 0 or step == 2:
        if not valid_name(value):
            return "Please use letters only (minimum 3 characters)."
    elif step == 1:
        if not valid_date(value):
            return "Enter a valid past date, for example 2015-08-24."
    elif step == 3:
        if not valid_phone(value):
            return "Phone number must be exactly 10 digits."
    elif step == 4:
        if not valid_email(value):
            return "That does not look like a valid email address."
    elif step == 5:
        if find_class(value) is None:
            return "Please choose one of the listed classes."
    return ""


def handle_apply(value):
    global apply_step
    error = check_apply_answer(apply_step, value)
    if error != "":
        show_bot(error)
        return

    form_data.append(value)
    apply_step += 1
    if apply_step < len(questions):
        show_bot(questions[apply_step])
    else:
        set_mode("chat")
        finish_application()


def finish_application():
    name = form_data[0].title()
    dob = form_data[1]
    parent = form_data[2].title()
    phone = form_data[3]
    email = form_data[4]
    class_name = find_class(form_data[5])

    seats = run_query("SELECT seats_available FROM classes "
                      "WHERE class_name = %s", (class_name,))[0][0]
    if seats <= 0:
        show_bot("Sorry, no seats are left in " + class_name + ".")
        return

    same = run_query("SELECT app_id FROM applications WHERE student_name = %s "
                     "AND dob = %s AND class_applied = %s",
                     (name, dob, class_name))
    if len(same) > 0:
        show_bot("An application already exists for this student. "
                 "Your application ID is " + str(same[0][0]))
        return

    app_id = run_query(
        "INSERT INTO applications (student_name, dob, parent_name, phone, "
        "email, class_applied) VALUES (%s, %s, %s, %s, %s, %s)",
        (name, dob, parent, phone, email, class_name), fetch=False)
    show_bot("Application submitted successfully!\n"
             "Your application ID is " + str(app_id) + " - status: Pending")


def handle_status(value):
    set_mode("chat")
    if not value.isdigit():
        show_bot("The application ID must be a number.")
        return

    rows = run_query("SELECT student_name, class_applied, status, applied_on "
                     "FROM applications WHERE app_id = %s", (int(value),))
    if len(rows) == 0:
        show_bot("No application found with that ID.")
    else:
        name, class_name, status, applied_on = rows[0]
        show_bot("{} - {} - status: {} (applied on {})".format(
            name, class_name, status, str(applied_on)[:10]))


def handle_admin_login(value):
    if value == ADMIN_PASSWORD:
        set_mode("admin_menu")
        show_bot("Login successful.\n" + ADMIN_MENU)
    else:
        set_mode("chat")
        show_bot("Wrong password.")


def view_applications():
    rows = run_query("SELECT app_id, student_name, class_applied, phone, status "
                     "FROM applications ORDER BY app_id")
    if len(rows) == 0:
        show_bot("No applications yet.")
        return

    text = "All applications:\n"
    text += "{:<4} {:<20} {:<10} {:<12} {}\n".format(
        "ID", "Student", "Class", "Phone", "Status")
    for r in rows:
        text += "{:<4} {:<20} {:<10} {:<12} {}\n".format(*r)
    show_bot(text.rstrip())


def view_chat_log():
    rows = run_query("SELECT user_msg, bot_reply, logged_at FROM chat_log "
                     "ORDER BY log_id DESC LIMIT 5")
    if len(rows) == 0:
        show_bot("The chat log is empty.")
        return

    text = "Last 5 chats:\n"
    for user_msg, bot_reply, logged_at in rows:
        text += "[{}] You: {} | Bot: {}\n".format(
            str(logged_at)[:19], user_msg, bot_reply[:40])
    show_bot(text.rstrip())


def handle_admin_menu(choice):
    if choice == "1":
        view_applications()
        show_bot(ADMIN_MENU)
    elif choice == "2":
        set_mode("admin_id")
        show_bot("Application ID:")
    elif choice == "3":
        set_mode("faq_keywords")
        show_bot("Keywords (comma separated):")
    elif choice == "4":
        view_chat_log()
        show_bot(ADMIN_MENU)
    elif choice == "5":
        set_mode("chat")
        show_bot("Back to the chatbot. How can I help you?")
    else:
        show_bot("Invalid choice. Please type a number from 1 to 5.")


def handle_admin_id(value):
    global selected_app
    if not value.isdigit():
        show_bot("ID must be a number.")
        return

    rows = run_query("SELECT class_applied, status FROM applications "
                     "WHERE app_id = %s", (int(value),))
    if len(rows) == 0:
        show_bot("No such application.")
        return

    selected_app = [int(value), rows[0][0], rows[0][1]]
    set_mode("admin_new_status")
    show_bot("Current status is " + rows[0][1] + ".\n"
             "New status (Approved / Rejected / Pending):")


def handle_new_status(value):
    new = value.strip().title()
    if new not in ("Approved", "Rejected", "Pending"):
        show_bot("Invalid status. Type Approved, Rejected or Pending.")
        return

    app_id = selected_app[0]
    class_name = selected_app[1]
    old = selected_app[2]
    set_mode("admin_menu")

    if new == "Approved" and old != "Approved":  # approval uses one seat
        seats = run_query("SELECT seats_available FROM classes "
                          "WHERE class_name = %s", (class_name,))[0][0]
        if seats <= 0:
            show_bot("Cannot approve: no seats left in " + class_name)
            show_bot(ADMIN_MENU)
            return
        run_query("UPDATE classes SET seats_available = seats_available - 1 "
                  "WHERE class_name = %s", (class_name,), fetch=False)
    elif old == "Approved" and new != "Approved":  # give the seat back
        run_query("UPDATE classes SET seats_available = seats_available + 1 "
                  "WHERE class_name = %s", (class_name,), fetch=False)

    run_query("UPDATE applications SET status = %s WHERE app_id = %s",
              (new, app_id), fetch=False)
    show_bot("Status updated to " + new)
    show_bot(ADMIN_MENU)


def handle_faq_keywords(value):
    global new_keywords
    cleaned = ""
    for k in value.split(","):
        k = k.strip().lower()
        if k != "":
            if cleaned != "":
                cleaned += ","
            cleaned += k

    if cleaned == "":
        show_bot("Keywords cannot be empty.")
        return

    new_keywords = cleaned
    set_mode("faq_answer")
    show_bot("Answer:")


def handle_faq_answer(value):
    if value == "":
        show_bot("Answer cannot be empty.")
        return

    run_query("INSERT INTO faq (keywords, answer) VALUES (%s, %s)",
              (new_keywords, value), fetch=False)
    set_mode("admin_menu")
    show_bot("New FAQ added.")
    show_bot(ADMIN_MENU)


def handle_chat(message):
    words = split_words(message)
    finished = False

    if has_any(words, ["bye", "exit", "quit"]):
        reply = "Thank you for visiting. Goodbye!"
        show_bot(reply)
        finished = True
    elif has_any(words, GREETINGS):
        reply = "Hello! How can I help you with admissions today?"
        show_bot(reply)
    elif "admin" in words:
        reply = "[Admin panel used]"
        set_mode("admin_login")
        show_bot("Enter admin password:")
    elif "status" in words:
        reply = "[Status checked]"
        set_mode("status")
        show_bot("Please enter your application ID:")
    elif has_any(words, ["apply", "register", "enroll", "enrol"]):
        reply = "[Application form used]"
        start_application()
    elif has_any(words, ["seat", "seats", "fee", "fees", "vacancy", "classes"]):
        reply = "[Seat and fee table shown]"
        show_class_info()
    else:
        reply = find_answer(message)
        if reply is None:
            reply = ("Sorry, I did not understand. Try asking about documents, "
                     "age, dates, contact, scholarships or type 'apply'.")
        show_bot(reply)

    log_chat(message, reply)

    if finished:
        entry.config(state="disabled")
        send_button.config(state="disabled")
        root.after(1500, root.destroy)


def process_message(message):
    if mode == "chat":
        handle_chat(message)
        return

    if message.lower() == "cancel":
        set_mode("chat")
        show_bot("Cancelled. How else can I help you?")
    elif mode == "apply":
        handle_apply(message)
    elif mode == "status":
        handle_status(message)
    elif mode == "admin_login":
        handle_admin_login(message)
    elif mode == "admin_menu":
        handle_admin_menu(message)
    elif mode == "admin_id":
        handle_admin_id(message)
    elif mode == "admin_new_status":
        handle_new_status(message)
    elif mode == "faq_keywords":
        handle_faq_keywords(message)
    elif mode == "faq_answer":
        handle_faq_answer(message)


def on_send(event=None):
    message = entry.get().strip()
    if message == "":
        return
    entry.delete(0, tk.END)

    if mode == "admin_login":
        show_user("*" * len(message))
    else:
        show_user(message)

    try:
        process_message(message)
    except mysql.connector.Error as err:
        set_mode("chat")
        show_bot("Database error: " + str(err))


def quick_send(text):
    if mode != "chat":
        show_bot("Please finish the current step first, or type 'cancel'.")
        return
    entry.delete(0, tk.END)
    entry.insert(0, text)
    on_send()


# ---------------- window ----------------
root = tk.Tk()
root.title("DAV Public School - Admission Assistant")
root.geometry("640x620")
root.config(bg="#f4f6fb")

header = tk.Label(root, text="DAV PUBLIC SCHOOL - ADMISSION ASSISTANT",
                  bg="#1f3a68", fg="white", font=("Arial", 13, "bold"),
                  pady=10)
header.pack(fill="x")

chat_frame = tk.Frame(root, bg="#f4f6fb")
chat_frame.pack(fill="both", expand=True, padx=10, pady=(10, 5))

scroll = tk.Scrollbar(chat_frame)
scroll.pack(side="right", fill="y")

chat_box = tk.Text(chat_frame, wrap="word", state="disabled",
                   font=("Courier New", 10), bg="white", padx=8, pady=8,
                   yscrollcommand=scroll.set)
chat_box.pack(side="left", fill="both", expand=True)
scroll.config(command=chat_box.yview)

chat_box.tag_config("user", foreground="#0b5394")
chat_box.tag_config("bot", foreground="#1b5e20")

button_frame = tk.Frame(root, bg="#f4f6fb")
button_frame.pack(fill="x", padx=10)

tk.Button(button_frame, text="Apply",
          command=lambda: quick_send("apply")).pack(side="left", padx=3)
tk.Button(button_frame, text="Check Status",
          command=lambda: quick_send("status")).pack(side="left", padx=3)
tk.Button(button_frame, text="Seats & Fees",
          command=lambda: quick_send("fees")).pack(side="left", padx=3)
tk.Button(button_frame, text="Documents",
          command=lambda: quick_send("documents")).pack(side="left", padx=3)

input_frame = tk.Frame(root, bg="#f4f6fb")
input_frame.pack(fill="x", padx=10, pady=10)

entry = tk.Entry(input_frame, font=("Arial", 12))
entry.pack(side="left", fill="x", expand=True, ipady=5)
entry.bind("<Return>", on_send)
entry.focus()

send_button = tk.Button(input_frame, text="Send", width=8, bg="#1f3a68",
                        fg="white", command=on_send)
send_button.pack(side="right", padx=(8, 0))

show_bot("Hello! Ask me about documents, age, dates, fees, seats, "
         "or type 'apply' to apply and 'status' to track. 'bye' exits.")

try:
    run_query("SELECT 1")
except mysql.connector.Error as err:
    show_bot("WARNING: could not connect to the database.\n" + str(err))

root.mainloop()