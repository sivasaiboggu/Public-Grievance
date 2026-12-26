import { Wordmark } from "./Wordmark";
export function AuthPhotoPane() {
  return (
    <aside className="auth-hero-pane">
      <Wordmark />
      <div>
        <span className="kicker">Kochi, Kerala · Academic demo</span>
        <h1>
          Public Grievance
          <br />
          Redressal Portal
        </h1>
        <p>File a report, follow local repairs and check the outcome.</p>
      </div>
    </aside>
  );
}
