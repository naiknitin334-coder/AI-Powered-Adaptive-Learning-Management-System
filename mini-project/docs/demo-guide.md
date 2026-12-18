# End-to-End Demo Script

Follow this walkthrough to demonstrate all MVP acceptance criteria:

1. **Register & Login:**
   - Open `http://localhost:5173/register` and create a student account.
   - Verify redirect to the **Student Dashboard**.

2. **Upload PDF Material:**
   - Navigate to **Materials** (`/materials`).
   - Upload a text-based PDF (e.g., Computer Networks lecture notes on TCP, UDP, DNS, IP).
   - Confirm status shows `processed` with extracted page count and character count.
   - *(Optional negative check)* Upload a non-PDF or blank image-only PDF to observe clear validation / `failed` status messages.

3. **Generate Quiz:**
   - Open the processed material details page.
   - Select **10 questions** and **Mixed** difficulty, then click **Generate & Start Quiz**.

4. **Take & Submit Quiz:**
   - Answer questions using **Next** / **Previous** and the **Question Navigator**.
   - Refresh the page mid-quiz to confirm timer and answers persist.
   - Click **Submit Quiz** and confirm submission.

5. **Review Results:**
   - View total score, accuracy percentage, correct/incorrect/unanswered counts, and per-question explanations.

6. **Analytics & Personalized Study Plan:**
   - Open **Analytics** (`/analytics`) to inspect the topic accuracy bar chart and classifications (`Needs revision`, `Needs practice`, `Performing well`, or `Not enough data` for topics under 3 attempts).
   - Open **Study Plan** (`/study-plan`) to inspect recommendations linked to your material and mark a task completed.
