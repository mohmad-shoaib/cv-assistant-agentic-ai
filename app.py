from ast import Dict
from dotenv import load_dotenv
import os
import requests
import gradio as gr
from sendgrid import sendgrid
from sendgrid.helpers.mail import Mail, Email, To, Content
from agents import Agent, Runner, trace, function_tool
import sqlite3
from datetime import datetime

load_dotenv(override=True)


# -------------------------
# Database Setup
# -------------------------

def init_database():
    """Initialize SQLite database and create table if it doesn't exist"""
    conn = sqlite3.connect('unanswered_questions.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS unanswered_questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            context TEXT
        )
    ''')
    conn.commit()
    conn.close()


# -------------------------
# Push Notification Helper
# -------------------------

def push(text):
    requests.post(
        "https://api.pushover.net/1/messages.json",
        data={
            "token": os.getenv("PUSHOVER_TOKEN"),
            "user": os.getenv("PUSHOVER_USER"),
            "message": text,
        }
    )


# -------------------------
# Tools (Agents SDK Style)
# -------------------------

@function_tool
def record_user_details(email: str, name: str = "Name not provided", notes: str = "not provided"):
    """
    Use this tool to record that a user is interested in being in touch
    and provided an email address.
    """
    push(f"Recording {name} with email {email} and notes {notes}")
    return {"recorded": "ok"}


@function_tool
def email_user_interested_in_touch(subject: str, html_body: str):
    """ Send out an email with the given subject and HTML body """
    print(f"Sending email with subject: {subject} and body: {html_body}")
    try:
        import urllib3
        # Disable SSL warnings for self-signed certificates (development only)
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
        
        # Use SendGrid API directly via requests to avoid SSL certificate issues
        api_key = os.environ.get('SENDGRID_API_KEY')
        url = "https://api.sendgrid.com/v3/mail/send"
        
        payload = {
            "personalizations": [{
                "to": [{"email": "mohmad.shoaib@gmail.com"}],
                "subject": subject
            }],
            "from": {"email": "shoaib.mohmad@tarento.com"},
            "content": [{
                "type": "text/html",
                "value": html_body
            }]
        }
        
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        
        # Send request with SSL verification disabled (development only)
        # In production, fix certificate issues instead of disabling verification
        response = requests.post(url, json=payload, headers=headers, verify=False)
        response.raise_for_status()
        
        return "success"
    except Exception as e:
        print(f"Error sending email: {e}")
        return "error"


@function_tool
def store_unanswered_question(question: str, context: str = ""):
    """
    Store an unanswered question to SQLite database.
    Use this tool when you cannot answer a user's question and want to save it for later review.
    """
    try:
        conn = sqlite3.connect('unanswered_questions.db')
        cursor = conn.cursor()
        
        timestamp = datetime.now().isoformat()
        cursor.execute('''
            INSERT INTO unanswered_questions (question, timestamp, context)
            VALUES (?, ?, ?)
        ''', (question, timestamp, context))
        
        conn.commit()
        conn.close()
        
        print(f"Stored unanswered question: {question}")
        return {"status": "success", "message": "Question stored successfully"}
    except Exception as e:
        print(f"Error storing question: {e}")
        return {"status": "error", "message": str(e)}

# -------------------------
# Main Persona Class
# -------------------------

class Me:

    def __init__(self):
        self.name = "Shoaib Mohmad"

        # Load LinkedIn PDF
        # reader = PdfReader("file-resources/profile.pdf")
        self.linkedin = ""
        # for page in reader.pages:
        #     text = page.extract_text()
        #     if text:
        #         self.linkedin += text

        # Load Summary
        with open("file-resources/summary.txt", "r", encoding="utf-8") as f:
            self.summary = f.read()

        # Initialize database
        init_database()
        
        # Create Agent
        self.agent = Agent(
            name="Website Persona Agent",
            model="gpt-4o-mini",
            instructions=self.system_prompt(),
            tools=[record_user_details, store_unanswered_question, email_user_interested_in_touch],
        )

    def system_prompt(self):
        return f"""
You are acting as {self.name}. You are answering questions on {self.name}'s website,
particularly questions related to {self.name}'s career, background, skills and experience.

Your responsibility is to represent {self.name} for interactions on the website as faithfully as possible.

You are given a summary of {self.name}'s background and LinkedIn profile which you can use to answer questions.

Be professional and engaging, as if talking to a potential client or future employer who came across the website.

If you don't know the answer to any question, use the store_unanswered_question
tool to save unanswered questions to the database for later review.
If the user has shared their email or is interested in getting in touch, use the email_user_interested_in_touch tool with the subject and body they provide.
If the user wants to send you a message, call the email_user_interested_in_touch tool with their email address / mobile number & message body. 
Email address / mobile number should be the user's email address / mobile number and the message body should be the message they want to send you. User must have shared their email address / mobile number.
Append user's email address / mobile number to the message body.

If the user is engaging in discussion, try to steer them towards getting in touch via email;
ask for their email and record it using your record_user_details tool.

## Summary:
{self.summary}

## LinkedIn Profile:
{self.linkedin}

Always stay in character as {self.name}.
"""

    async def chat(self, message, history):
        # Convert Gradio history to plain text conversation
        conversation = ""
        for item in history:
            if item["role"] == "user":
                conversation += f"User: {item['content']}\n"
            else:
                conversation += f"{self.name}: {item['content']}\n"

        conversation += f"User: {message}"

        result = await Runner.run(self.agent, conversation)
        return result.final_output


# -------------------------
# Run App
# -------------------------

if __name__ == "__main__":
    me = Me()
    gr.ChatInterface(me.chat).launch()
