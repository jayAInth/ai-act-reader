import type { Metadata } from "next";

/** AWS Amplify answers in-app navigation to ready-made pages with a full page, so the browser reloads and loses unsaved work. */
export const dynamic = "force-dynamic";

export const metadata: Metadata = { title: "Privacy" };

export default function Page() {
  return (
    <main id="main" className="page prose" tabIndex={-1}>
      <h1>Privacy</h1>
      <h2>When you search or read</h2>
      <p>
        The search runs in your browser. What you type is not sent anywhere until you press Ask.
      </p>
      <h2>When you ask</h2>
      <p>
        Your question goes to our server and from there to an AI service, together with passages of
        the Act. With a follow-up question, your last question and its answer are sent too. The AI
        service processes the text to create the answer. The provider is Groq (USA) or, when its free plan is full, OpenRouter (USA), which passes the text on to the company that runs the model, and
        its own terms say how long it may keep requests.
      </p>
      <p>
        This app does not store your question or the answer and does not write them to its logs. Do
        not enter personal or confidential data.
      </p>
      <h2>How requests are counted</h2>
      <p>
        To limit the number of free questions, the server makes a code from your IP address and a
        secret key. The code changes every day. Only this code, a random number for each question and
        their counts are stored, and they are set to expire within two days. The app does not store
        the address itself. The hosting service may keep ordinary access logs.
      </p>
      <h2>In your browser</h2>
      <p>
        Your questions and answers are kept in the local storage of your browser, so that you can
        open them again under "Recent". They stay until you delete them there or clear the data of
        this site. The theme, the state of the sidebar and the way back to your answer are kept in the browser too. On a shared
        computer, use "Clear all" when you are done. There are no cookies and no analytics.
      </p>
      <h2>Contact</h2>
      <p>Jayanth Balaji Uppu, <a href="mailto:j.uppu@yahoo.com">j.uppu@yahoo.com</a></p>
    </main>
  );
}
