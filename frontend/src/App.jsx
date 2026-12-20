import { useEffect, useMemo, useState } from "react";

const API_BASE = import.meta.env.DEV ? "/api" : "";

const SUBJECTS = [
  ["physics", "Physics"],
  ["chemistry", "Chemistry"],
  ["mathematics", "Mathematics"],
  ["biology", "Biology"],
  ["computer_science", "Computer Science"],
  ["english", "English"],
  ["accountancy", "Accountancy"],
  ["business_studies", "Business Studies"],
  ["economics", "Economics"],
  ["banking", "Banking"],
  ["history", "History"],
  ["political_science", "Political Science"],
  ["sociology", "Sociology"],
  ["education", "Education"],
  ["geography", "Geography"],
  ["hindi", "Hindi"],
  ["bengali", "Bengali"],
  ["sanskrit", "Sanskrit"],
  ["environmental_studies", "Environmental Studies"],
];

const STREAM_SUBJECTS = {
  Science: ["physics", "chemistry", "mathematics", "biology", "computer_science", "english"],
  Commerce: ["english", "accountancy", "business_studies", "economics", "banking", "mathematics"],
  Arts: [
    "english",
    "history",
    "political_science",
    "sociology",
    "education",
    "geography",
    "hindi",
    "bengali",
    "sanskrit",
    "environmental_studies",
  ],
};

const initialProfile = {
  gender: "M",
  stream: "Science",
  physics: 0,
  chemistry: 0,
  mathematics: 0,
  biology: 0,
  computer_science: 0,
  english: 0,
  interest_physics: 0,
  interest_chemistry: 0,
  interest_mathematics: 0,
  interest_biology: 0,
  interest_computer_science: 0,
  interest_english: 0,
  analytical: 0,
  verbal: 0,
  creativity: 0,
  numerical: 0,
};

const KNOWLEDGE_QUESTIONS = [
  {
    question: "What force keeps planets in orbit around the Sun?",
    options: ["Magnetism", "Gravity", "Friction", "Electricity"],
    answer: "Gravity",
  },
  {
    question: "Which subject of study deals with the structure of matter?",
    options: ["Chemistry", "History", "Geography", "Accountancy"],
    answer: "Chemistry",
  },
  {
    question: "What is 12 multiplied by 8?",
    options: ["86", "96", "108", "112"],
    answer: "96",
  },
  {
    question: "Which of these is a primary source of written history?",
    options: ["A map", "A diary", "A poem", "A model"],
    answer: "A diary",
  },
  {
    question: "In business, what does revenue refer to?",
    options: ["Total income", "Office rent", "Employee tax", "Loan balance"],
    answer: "Total income",
  },
  {
    question: "Which skill helps you divide a problem into logical steps?",
    options: ["Memorisation", "Analytical thinking", "Drawing", "Public speaking"],
    answer: "Analytical thinking",
  },
  {
    question: "What is the main function of a dictionary?",
    options: ["Store numbers", "Explain words", "Draw maps", "Record scores"],
    answer: "Explain words",
  },
  {
    question: "Which branch of biology studies living organisms and their environment?",
    options: ["Ecology", "Geology", "Astronomy", "Economics"],
    answer: "Ecology",
  },
  {
    question: "A balanced account of income and expenses is usually found in:",
    options: ["A ledger", "A poem", "A timetable", "A syllabus"],
    answer: "A ledger",
  },
  {
    question: "Which aptitude is most important for solving numerical problems?",
    options: ["Verbal ability", "Creativity", "Numerical reasoning", "Memory recall"],
    answer: "Numerical reasoning",
  },
];

function App() {
  const [profile, setProfile] = useState(initialProfile);
  const [topK, setTopK] = useState(5);
  const [filterByStream, setFilterByStream] = useState(true);
  const [result, setResult] = useState(null);
  const [health, setHealth] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [activeView, setActiveView] = useState("home");
  const [quizIndex, setQuizIndex] = useState(0);
  const [quizAnswers, setQuizAnswers] = useState({});
  const [quizFinished, setQuizFinished] = useState(false);
  const [accountMenuOpen, setAccountMenuOpen] = useState(false);
  const [authMode, setAuthMode] = useState("");
  const [authNotice, setAuthNotice] = useState("");
  const [authBusy, setAuthBusy] = useState(false);
  const [currentUser, setCurrentUser] = useState(null);
  const [adminUsers, setAdminUsers] = useState([]);
  const [selectedAdminUser, setSelectedAdminUser] = useState(null);
  const [adminLoading, setAdminLoading] = useState(false);
  const [adminError, setAdminError] = useState("");

  useEffect(() => {
    fetch(`${API_BASE}/health`)
      .then((response) => response.ok ? response.json() : Promise.reject())
      .then(setHealth)
      .catch(() => setHealth({ status: "offline", model_loaded: false }));
    fetch(`${API_BASE}/auth/me`)
      .then((response) => response.ok ? response.json() : Promise.reject())
      .then((data) => {
        if (data.user) {
          setCurrentUser(data.user);
          setActiveView(data.user.role === "admin" ? "admin" : "discovery");
        }
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (currentUser?.role === "admin" && activeView === "admin") {
      loadAdminUsers();
    }
  }, [currentUser, activeView]);

  const activeSubjects = useMemo(
    () => STREAM_SUBJECTS[profile.stream] ?? STREAM_SUBJECTS.Science,
    [profile.stream],
  );

  const updateProfile = (key, value) => {
    setProfile((current) => ({ ...current, [key]: value }));
  };

  const switchStream = (stream) => {
    setProfile((current) => ({ ...current, stream }));
  };

  const selectQuizAnswer = (answer) => {
    setQuizAnswers((current) => ({ ...current, [quizIndex]: answer }));
  };

  const nextQuizQuestion = () => {
    if (quizIndex === KNOWLEDGE_QUESTIONS.length - 1) {
      setQuizFinished(true);
      return;
    }
    setQuizIndex((current) => current + 1);
  };

  const previousQuizQuestion = () => {
    setQuizIndex((current) => Math.max(0, current - 1));
  };

  const resetQuiz = () => {
    setQuizIndex(0);
    setQuizAnswers({});
    setQuizFinished(false);
  };

  const quizScore = KNOWLEDGE_QUESTIONS.reduce(
    (score, item, index) => score + (quizAnswers[index] === item.answer ? 1 : 0),
    0,
  );

  const openAuth = (mode) => {
    setAccountMenuOpen(false);
    setAuthMode(mode);
    setAuthNotice("");
  };

  const loadAdminUsers = async () => {
    setAdminLoading(true);
    setAdminError("");
    try {
      const response = await fetch(`${API_BASE}/admin/users`);
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Unable to load users");
      setAdminUsers(data.users);
    } catch (requestError) {
      setAdminError(requestError.message);
    } finally {
      setAdminLoading(false);
    }
  };

  const loadAdminUserDetail = async (userId) => {
    setAdminError("");
    try {
      const response = await fetch(`${API_BASE}/admin/users/${userId}`);
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Unable to load user activity");
      setSelectedAdminUser(data);
    } catch (requestError) {
      setAdminError(requestError.message);
    }
  };

  const submitAuth = async (event) => {
    event.preventDefault();
    setAuthBusy(true);
    setAuthNotice("");
    const form = new FormData(event.currentTarget);
    const payload = authMode === "admin"
      ? { password: form.get("password") }
      : {
          email: form.get("email"),
          password: form.get("password"),
          ...(authMode === "signup" ? {
            name: form.get("name"),
            consent: form.get("consent") === "on",
          } : {}),
        };
    const endpoint = authMode === "admin"
      ? "/admin/login"
      : authMode === "signup" ? "/auth/signup" : "/auth/login";

    try {
      const response = await fetch(`${API_BASE}${endpoint}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Unable to authenticate");
      setCurrentUser(data.user);
      setAuthMode("");
      setActiveView(data.user.role === "admin" ? "admin" : "discovery");
    } catch (requestError) {
      setAuthNotice(requestError.message);
    } finally {
      setAuthBusy(false);
    }
  };

  const logout = async () => {
    await fetch(`${API_BASE}/auth/logout`, { method: "POST" });
    setCurrentUser(null);
    setAccountMenuOpen(false);
    setSelectedAdminUser(null);
    setAdminUsers([]);
    setActiveView("discovery");
  };

  const submitProfile = async (event) => {
    event.preventDefault();
    setLoading(true);
    setError("");

    try {
      const response = await fetch(
        `${API_BASE}/recommend?top_k=${topK}&filter_by_stream=${filterByStream}`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            ...profile,
            knowledge_score: quizFinished ? quizScore : 0,
            knowledge_completed: quizFinished,
            quiz_answers: quizFinished
              ? Object.fromEntries(
                  KNOWLEDGE_QUESTIONS.map((item, index) => [
                    item.question,
                    quizAnswers[index],
                  ]),
                )
              : {},
          }),
        },
      );

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || "Unable to generate recommendations");
      }
      setResult(data);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <button className="brand" type="button" aria-label="CareeSwift home">
          <img className="brand-logo sidebar-logo" src="/brand-logo.png" alt="CareeSwift AI logo" />
        </button>

        <nav className="nav-list" aria-label="Main navigation">
          <button
            className={`nav-item ${activeView === "home" ? "active" : ""}`}
            type="button"
            onClick={() => setActiveView("home")}
          >
            <span>Home</span>
          </button>
          <button
            className={`nav-item ${activeView === "discovery" ? "active" : ""}`}
            type="button"
            onClick={() => {
              if (currentUser?.role === "user") {
                setActiveView("discovery");
              } else {
                openAuth("signup");
              }
            }}
          >
            <span>Course finder</span>
          </button>
        </nav>

        <div className={`system-status ${health?.model_loaded ? "online" : "offline"}`}>
          <span className="status-dot" />
          <div>
            <strong>{health?.model_loaded ? "Model online" : "Checking model"}</strong>
            <small>{health?.model_loaded ? "Ready to recommend" : "Backend unavailable"}</small>
          </div>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div>
            <p className="eyebrow">
              {activeView === "quiz"
                ? "KNOWLEDGE ASSESSMENT"
                : activeView === "admin"
                  ? "LOCAL ADMINISTRATION"
                  : activeView === "home"
                    ? "CAREESWIFT AI"
                    : "STUDENT PLANNER"}
            </p>
            <h1>
              {activeView === "quiz"
                ? "Check your knowledge"
                : activeView === "admin"
                  ? "User activity dashboard"
                  : activeView === "home"
                    ? "Your future starts with a direction."
                    : "Find your best-fit course"}
            </h1>
          </div>
          <div className="topbar-meta">
            <span>AI powered</span>
            <div className="account-control">
              <button
                className="avatar"
                type="button"
                aria-label="Open account options"
                aria-expanded={accountMenuOpen}
                aria-haspopup="menu"
                onClick={() => setAccountMenuOpen((open) => !open)}
              >
                CS
              </button>
              {accountMenuOpen && (
                <div className="account-menu" role="menu">
                  <p>{currentUser ? `Signed in as ${currentUser.name}` : "Welcome to CareeSwift"}</p>
                  {currentUser ? (
                    <>
                      {currentUser.role === "admin" && (
                        <button
                          type="button"
                          role="menuitem"
                          onClick={() => {
                            setAccountMenuOpen(false);
                            setActiveView("admin");
                          }}
                        >
                          User activity dashboard
                        </button>
                      )}
                      <button type="button" role="menuitem" onClick={logout}>Log out</button>
                    </>
                  ) : (
                    <>
                      <button type="button" role="menuitem" onClick={() => openAuth("login")}>Log in</button>
                      <button type="button" role="menuitem" onClick={() => openAuth("signup")}>Sign up</button>
                      <button type="button" role="menuitem" onClick={() => openAuth("admin")}>Admin access</button>
                    </>
                  )}
                </div>
              )}
            </div>
          </div>
        </header>

        {activeView === "admin" ? (
          <section className="admin-screen">
            <div className="admin-toolbar">
              <div>
                <h2>Signups and activity</h2>
                <p>Consent-based records stored locally. Inactive records are removed after 12 months.</p>
              </div>
              <button className="secondary-button" type="button" onClick={loadAdminUsers} disabled={adminLoading}>
                {adminLoading ? "Refreshing..." : "Refresh"}
              </button>
            </div>
            {adminError && <p className="error-message" role="alert">{adminError}</p>}
            <div className="admin-grid">
              <section className="admin-card">
                <h3>Registered users <span>{adminUsers.length}</span></h3>
                {adminLoading && adminUsers.length === 0 ? (
                  <p className="admin-empty">Loading users...</p>
                ) : adminUsers.length === 0 ? (
                  <p className="admin-empty">No signups recorded yet.</p>
                ) : (
                  <div className="user-table-wrap">
                    <table className="user-table">
                      <thead>
                        <tr><th>User</th><th>Activity</th><th>Joined</th><th /></tr>
                      </thead>
                      <tbody>
                        {adminUsers.map((user) => (
                          <tr key={user.id}>
                            <td><strong>{user.name}</strong><small>{user.email}</small></td>
                            <td>{user.activity_count} events<br />{user.recommendation_count} recommendations</td>
                            <td>{new Date(user.created_at).toLocaleDateString()}</td>
                            <td>
                              <button className="table-action" type="button" onClick={() => loadAdminUserDetail(user.id)}>
                                View
                              </button>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </section>

              <section className="admin-card activity-card">
                {!selectedAdminUser ? (
                  <div className="admin-empty">
                    <strong>Select a user</strong>
                    <span>View quiz answers, profile inputs, activity, and recommendations.</span>
                  </div>
                ) : (
                  <>
                    <div className="activity-title">
                      <div>
                        <p className="eyebrow">USER DETAILS</p>
                        <h3>{selectedAdminUser.user.name}</h3>
                        <span>{selectedAdminUser.user.email}</span>
                      </div>
                      <button className="table-action" type="button" onClick={() => setSelectedAdminUser(null)}>Close</button>
                    </div>
                    <p className="consent-stamp">Consent recorded {new Date(selectedAdminUser.user.consent_at).toLocaleString()}</p>
                    <h4>Activity timeline</h4>
                    <div className="activity-list">
                      {selectedAdminUser.events.map((event, index) => (
                        <article className="activity-event" key={`${event.occurred_at}-${index}`}>
                          <div><strong>{event.event_type.replaceAll("_", " ")}</strong><time>{new Date(event.occurred_at).toLocaleString()}</time></div>
                          <pre>{JSON.stringify(event.details, null, 2)}</pre>
                        </article>
                      ))}
                      {selectedAdminUser.events.length === 0 && <p className="admin-empty">No activity recorded.</p>}
                    </div>
                    <h4>Recommendation history</h4>
                    <div className="activity-list">
                      {selectedAdminUser.recommendations.map((run) => (
                        <details className="recommendation-history" key={run.id}>
                          <summary>
                            {run.stream} · Quiz {run.knowledge_score}/10 · {new Date(run.created_at).toLocaleString()}
                          </summary>
                          <p><strong>Options:</strong> Top {run.options.top_k}; stream filter {run.options.filter_by_stream ? "on" : "off"}</p>
                          <p><strong>Quiz answers:</strong> {Object.keys(run.quiz_answers).length ? Object.entries(run.quiz_answers).map(([question, answer]) => `${question}: ${answer}`).join(" · ") : "Not completed"}</p>
                          <p><strong>Profile:</strong></p>
                          <pre>{JSON.stringify(run.profile, null, 2)}</pre>
                          <p><strong>Recommendations:</strong></p>
                          <pre>{JSON.stringify(run.recommendations, null, 2)}</pre>
                        </details>
                      ))}
                      {selectedAdminUser.recommendations.length === 0 && <p className="admin-empty">No recommendations saved yet.</p>}
                    </div>
                  </>
                )}
              </section>
            </div>
          </section>
        ) : activeView === "home" ? (
          <div className="home-page">
            <section className="home-hero">
              <div className="home-hero-copy">
                <span className="home-kicker"><span /> YOUR NEXT CHAPTER STARTS HERE</span>
                <h2>Make your interests<br />a <em>career you love.</em></h2>
                <p>
                  Discover courses that fit your strengths, interests, and ambitions.
                  A clearer path to your future starts with one small step.
                </p>
                <div className="home-actions">
                  <button className="primary-button" type="button" onClick={() => openAuth("signup")}>
                    Create your free account <span aria-hidden="true">→</span>
                  </button>
                  <button className="home-login-button" type="button" onClick={() => openAuth("login")}>
                    I already have an account
                  </button>
                </div>
                <div className="home-trust">
                  <span className="trust-check">✓</span>
                  Personalized course matches
                  <span className="trust-divider" />
                  <span className="trust-check">✓</span>
                  Built around your strengths
                </div>
              </div>
              <div className="home-hero-art">
                <div className="hero-art-glow" />
                <img src="/career-paths.svg" alt="Illustration of students exploring different career paths" />
                <div className="floating-label label-career"><span>✦</span> Find your direction</div>
                <div className="floating-label label-growth"><span>↗</span> Grow with confidence</div>
              </div>
            </section>

            <section className="home-paths">
              <div className="home-section-heading">
                <div>
                  <p className="eyebrow">A LITTLE CLARITY GOES A LONG WAY</p>
                  <h2>Explore what’s possible</h2>
                </div>
                <p>Your interests are a starting point. We’ll help you connect them to a course and a future.</p>
              </div>
              <div className="path-cards">
                <article className="path-card path-science">
                  <div className="path-art science-art" aria-hidden="true">
                    <span className="science-orbit orbit-one" />
                    <span className="science-orbit orbit-two" />
                    <span className="science-core">✳</span>
                  </div>
                  <div><span className="path-index">01 / DISCOVER</span><h3>Science & technology</h3><p>Turn curiosity into ideas that move the world.</p></div>
                </article>
                <article className="path-card path-commerce">
                  <div className="path-art commerce-art" aria-hidden="true">
                    <span className="chart-bar bar-one" /><span className="chart-bar bar-two" /><span className="chart-bar bar-three" />
                    <span className="chart-arrow">↗</span>
                  </div>
                  <div><span className="path-index">02 / BUILD</span><h3>Business & commerce</h3><p>Find the spark behind your next big idea.</p></div>
                </article>
                <article className="path-card path-arts">
                  <div className="path-art arts-art" aria-hidden="true">
                    <span className="arts-sun" /><span className="arts-page page-one" /><span className="arts-page page-two" /><span className="arts-pencil" />
                  </div>
                  <div><span className="path-index">03 / EXPRESS</span><h3>Arts & humanities</h3><p>Shape perspectives and make your voice count.</p></div>
                </article>
              </div>
            </section>

            <section className="home-bottom-cta">
              <div><img className="brand-logo cta-logo" src="/brand-logo.png" alt="" /><span><strong>One profile. A clearer direction.</strong><small>Start exploring a future that feels like yours.</small></span></div>
              <button type="button" onClick={() => openAuth("signup")}>Get started <span aria-hidden="true">→</span></button>
            </section>
          </div>
        ) : activeView === "quiz" ? (
          <div className="quiz-layout">
            <section className="quiz-panel">
              {quizFinished ? (
                <div className="quiz-results">
                  <div className="score-ring" style={{ "--score": `${quizScore * 10}%` }}>
                    <div>
                      <strong>{quizScore}</strong>
                      <span>/10</span>
                    </div>
                  </div>
                  <p className="eyebrow">ASSESSMENT COMPLETE</p>
                  <h2>{quizScore >= 8 ? "Excellent knowledge" : quizScore >= 6 ? "Strong foundation" : "Keep exploring"}</h2>
                  <p>
                    You answered <strong>{quizScore}</strong> out of <strong>{KNOWLEDGE_QUESTIONS.length}</strong> questions correctly.
                  </p>
                  <div className="quiz-result-actions">
                    <button className="secondary-button" type="button" onClick={resetQuiz}>
                      Try again <span aria-hidden="true">↻</span>
                    </button>
                    <button
                      className="primary-button quiz-retry"
                      type="button"
                      onClick={() => {
                        setActiveView("discovery");
                        window.setTimeout(() => document.querySelector(".form-actions")?.scrollIntoView({ behavior: "smooth", block: "center" }), 0);
                      }}
                    >
                      Use for recommendations <span aria-hidden="true">→</span>
                    </button>
                  </div>
                </div>
              ) : (
                <>
                  <div className="quiz-heading">
                    <div>
                      <p className="eyebrow">QUESTION {quizIndex + 1} OF {KNOWLEDGE_QUESTIONS.length}</p>
                      <h2>{KNOWLEDGE_QUESTIONS[quizIndex].question}</h2>
                    </div>
                    <span className="quiz-progress-value">{Math.round(((quizIndex + 1) / KNOWLEDGE_QUESTIONS.length) * 100)}%</span>
                  </div>

                  <div className="quiz-progress" aria-label={`Question ${quizIndex + 1} of 10`}>
                    <span style={{ width: `${((quizIndex + 1) / KNOWLEDGE_QUESTIONS.length) * 100}%` }} />
                  </div>

                  <div className="quiz-options">
                    {KNOWLEDGE_QUESTIONS[quizIndex].options.map((option, index) => (
                      <button
                        className={`quiz-option ${quizAnswers[quizIndex] === option ? "selected" : ""}`}
                        type="button"
                        key={option}
                        onClick={() => selectQuizAnswer(option)}
                      >
                        <span className="option-letter">{String.fromCharCode(65 + index)}</span>
                        <span>{option}</span>
                        <span className="option-check" aria-hidden="true">✓</span>
                      </button>
                    ))}
                  </div>

                  <div className="quiz-actions">
                    <button
                      className="secondary-button"
                      type="button"
                      onClick={previousQuizQuestion}
                      disabled={quizIndex === 0}
                    >
                      ← Previous
                    </button>
                    <button
                      className="primary-button"
                      type="button"
                      onClick={nextQuizQuestion}
                      disabled={!quizAnswers[quizIndex]}
                    >
                      {quizIndex === KNOWLEDGE_QUESTIONS.length - 1 ? "View result" : "Next question"}
                      <span aria-hidden="true">→</span>
                    </button>
                  </div>
                </>
              )}
            </section>

            <aside className="quiz-summary">
              <p className="eyebrow">QUIZ STATUS</p>
              <h2>Knowledge Check</h2>
              <p>10 short questions across science, commerce, arts, and aptitude.</p>
              <div className="question-dots" aria-label="Question progress">
                {KNOWLEDGE_QUESTIONS.map((_, index) => (
                  <button
                    type="button"
                    key={index}
                    className={`${index === quizIndex && !quizFinished ? "current" : ""} ${quizAnswers[index] ? "answered" : ""}`}
                    onClick={() => {
                      setQuizFinished(false);
                      setQuizIndex(index);
                    }}
                  >
                    {index + 1}
                  </button>
                ))}
              </div>
              <div className="answered-count">
                <span>Answered</span>
                <strong>{Object.keys(quizAnswers).length}/{KNOWLEDGE_QUESTIONS.length}</strong>
              </div>
            </aside>
          </div>
        ) : (
        <div className="content-grid">
          <form className="profile-panel" onSubmit={submitProfile}>
            <section className="form-section">
              <div className="section-heading">
                <span className="step-number">1</span>
                <div>
                  <h2>Academic profile</h2>
                  <p>Tell us about your stream and strengths.</p>
                </div>
              </div>

              <div className="field-row">
                <label>
                  <span>Gender</span>
                  <select value={profile.gender} onChange={(event) => updateProfile("gender", event.target.value)}>
                    <option value="M">Male</option>
                    <option value="F">Female</option>
                  </select>
                </label>

                <div className="stream-field">
                  <span>Academic stream</span>
                  <div className="segmented">
                    {["Science", "Commerce", "Arts"].map((stream) => (
                      <button
                        key={stream}
                        type="button"
                        className={profile.stream === stream ? "selected" : ""}
                        onClick={() => switchStream(stream)}
                      >
                        {stream}
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            </section>

            <section className="form-section">
              <div className="section-heading">
                <span className="step-number">2</span>
                <div>
                  <h2>Subject performance</h2>
                  <p>Enter the subjects relevant to your stream.</p>
                </div>
              </div>

              <div className="subject-grid">
                {activeSubjects.map((subjectKey) => {
                  const label = SUBJECTS.find(([key]) => key === subjectKey)?.[1] ?? subjectKey;
                  return (
                    <label className="number-field" key={subjectKey}>
                      <span>{label}</span>
                      <div className="input-wrap">
                        <input
                          type="number"
                          min="0"
                          max="100"
                          value={profile[subjectKey] ?? 0}
                          onChange={(event) => updateProfile(subjectKey, Number(event.target.value))}
                        />
                        <small>/100</small>
                      </div>
                    </label>
                  );
                })}
              </div>
            </section>

            <section className="form-section">
              <div className="section-heading">
                <span className="step-number">3</span>
                <div>
                  <h2>Interests & aptitude</h2>
                  <p>Rate each area from 0 to 10.</p>
                </div>
              </div>

              <div className="interest-grid">
                {activeSubjects.map((subjectKey) => {
                  const label = SUBJECTS.find(([key]) => key === subjectKey)?.[1] ?? subjectKey;
                  const interestKey = `interest_${subjectKey}`;
                  return (
                    <label className="range-field" key={interestKey}>
                      <span>
                        {label}
                        <strong>{profile[interestKey] ?? 0}</strong>
                      </span>
                      <input
                        type="range"
                        min="0"
                        max="10"
                        value={profile[interestKey] ?? 0}
                        onChange={(event) => updateProfile(interestKey, Number(event.target.value))}
                      />
                    </label>
                  );
                })}
              </div>

              <div className="aptitude-grid">
                {[
                  ["analytical", "Analytical"],
                  ["verbal", "Verbal"],
                  ["creativity", "Creativity"],
                  ["numerical", "Numerical"],
                ].map(([key, label]) => (
                  <label className="range-field" key={key}>
                    <span>{label}<strong>{profile[key]}</strong></span>
                    <input
                      type="range"
                      min="0"
                      max="10"
                      value={profile[key]}
                      onChange={(event) => updateProfile(key, Number(event.target.value))}
                    />
                  </label>
                ))}
              </div>
            </section>

            <section className="knowledge-check-entry" id="knowledge-check-entry">
              <div className="section-heading">
                <span className="step-number">4</span>
                <div>
                  <h2>Knowledge Check</h2>
                  <p>Complete 10 questions to assess your general knowledge.</p>
                </div>
              </div>
              <button
                className="knowledge-check-button"
                type="button"
                onClick={() => setActiveView("quiz")}
              >
                <div>
                  <strong>{quizFinished ? `Knowledge score: ${quizScore}/10` : "Start knowledge check"}</strong>
                  <span>{quizFinished ? "Complete · Included with recommendations" : "10 questions · Multiple choice"}</span>
                </div>
                <span aria-hidden="true">→</span>
              </button>
            </section>

            <div className="form-actions">
              <label className="toggle-row">
                <input
                  type="checkbox"
                  checked={filterByStream}
                  onChange={(event) => setFilterByStream(event.target.checked)}
                />
                <span className="toggle" />
                Match my stream
              </label>

              <label className="topk-field">
                Show
                <select value={topK} onChange={(event) => setTopK(Number(event.target.value))}>
                  {[3, 5, 8, 10].map((count) => <option key={count} value={count}>{count}</option>)}
                </select>
              </label>

              <button className="primary-button" type="submit" disabled={loading}>
                {loading ? "Analyzing..." : quizFinished ? "Get combined recommendations" : "Get recommendations"}
                <span aria-hidden="true">→</span>
              </button>
            </div>

            {currentUser?.role !== "user" && (
              <p className="save-notice">
                <span>Sign in to save this profile and recommendation history to your account.</span>
                <button type="button" onClick={() => openAuth("signup")}>Create account</button>
              </p>
            )}
            {error && <div className="error-message" role="alert">{error}</div>}
          </form>

          <aside className="results-panel">
            <div className="results-heading">
              <div>
                <p className="eyebrow">YOUR MATCHES</p>
                <h2>{result ? "Recommended for you" : "Ready to discover"}</h2>
              </div>
              {result && <span className="match-count">{result.total_courses} matches</span>}
            </div>

            {!result ? (
              <div className="empty-state">
                <div className="empty-orbit">
                  <span>AI</span>
                </div>
                <h3>Your course matches appear here</h3>
                <p>Complete your profile and generate a personalized ranking.</p>
              </div>
            ) : (
              <>
                <div className="recommendation-list">
                  {result.recommendations.map((item, index) => (
                    <article className="recommendation-card" key={item.course}>
                      <div className="rank">{String(index + 1).padStart(2, "0")}</div>
                      <div className="course-details">
                        <p>Recommended course</p>
                        <h3>{item.course}</h3>
                      </div>
                      <div className="score">
                        {(() => {
                          const knowledgeScore = result.student_info.knowledge_completed
                            ? result.student_info.knowledge_score
                            : 0;
                          const modelMatch = Math.max(0, Math.round((item.score + 1) * 50));
                          const combinedMatch = result.student_info.knowledge_completed
                            ? Math.round((modelMatch * 0.75) + ((knowledgeScore / 10) * 100 * 0.25))
                            : modelMatch;
                          return (
                            <>
                              <strong>{combinedMatch}%</strong>
                              <span>{result.student_info.knowledge_completed ? "combined match" : "profile match"}</span>
                            </>
                          );
                        })()}
                      </div>
                    </article>
                  ))}
                </div>

                <div className="insights">
                  <h3>Your strengths</h3>
                  {result.student_info.knowledge_completed && (
                    <div className="knowledge-result-summary">
                      <span>Knowledge Check</span>
                      <strong>{result.student_info.knowledge_score}/10</strong>
                    </div>
                  )}
                  {result.student_info.key_subjects.slice(0, 3).map((subject) => (
                    <div className="insight-row" key={subject.subject}>
                      <span>{subject.subject.replaceAll("_", " ")}</span>
                      <div className="insight-bar"><i style={{ width: `${subject.score}%` }} /></div>
                      <strong>{subject.score}</strong>
                    </div>
                  ))}
                </div>
              </>
            )}
          </aside>
        </div>
        )}
      </main>
      {authMode && (
        <div
          className="auth-backdrop"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) setAuthMode("");
          }}
        >
          <section className="auth-dialog" role="dialog" aria-modal="true" aria-labelledby="auth-title">
            <button className="auth-close" type="button" aria-label="Close dialog" onClick={() => setAuthMode("")}>×</button>
            <img className="brand-logo auth-logo" src="/brand-logo.png" alt="CareeSwift AI logo" />
            <p className="eyebrow">
              {authMode === "admin" ? "LOCAL ADMINISTRATION" : authMode === "login" ? "WELCOME BACK" : "GET STARTED"}
            </p>
            <h2 id="auth-title">
              {authMode === "admin" ? "Admin access" : authMode === "login" ? "Log in to your account" : "Create your account"}
            </h2>
            <p className="auth-description">
              {authMode === "admin"
                ? "Enter the local administrator password configured on this system."
                : authMode === "login"
                  ? "Continue planning your next steps."
                  : "Create an account to save your profile and recommendation history."}
            </p>
            <form className="auth-form" onSubmit={submitAuth}>
              {authMode === "signup" && (
                <label>
                  Full name
                  <input type="text" name="name" autoComplete="name" placeholder="Your name" required />
                </label>
              )}
              {authMode !== "admin" && (
                <label>
                  Email address
                  <input type="email" name="email" autoComplete="email" placeholder="you@example.com" required />
                </label>
              )}
              {authMode === "signup" && (
                <label className="consent-label">
                  <input type="checkbox" name="consent" required />
                  <span>
                    I consent to local storage of my account, academic profile, quiz answers, recommendations, and activity timestamps.
                    Records are removed after 12 months without activity. Passwords are stored as hashes; keystrokes and location are not tracked.
                  </span>
                </label>
              )}
              <label>
                {authMode === "admin" ? "Administrator password" : "Password"}
                <input
                  type="password"
                  name="password"
                  autoComplete={authMode === "login" ? "current-password" : "new-password"}
                  placeholder={authMode === "admin" ? "Admin password" : "Enter your password"}
                  minLength={authMode === "signup" ? "8" : undefined}
                  required
                />
              </label>
              <button className="primary-button auth-submit" type="submit" disabled={authBusy}>
                {authBusy ? "Please wait..." : authMode === "admin" ? "Open dashboard" : authMode === "login" ? "Log in" : "Create account"}
                <span aria-hidden="true">→</span>
              </button>
              {authNotice && <p className="auth-notice" role="status">{authNotice}</p>}
            </form>
            {authMode !== "admin" ? (
              <p className="auth-switch">
                {authMode === "login" ? "New here?" : "Already have an account?"}
                <button type="button" onClick={() => openAuth(authMode === "login" ? "signup" : "login")}>
                  {authMode === "login" ? "Sign up" : "Log in"}
                </button>
              </p>
            ) : (
              <p className="auth-preview-note">Set CAREE_ADMIN_PASSWORD before starting the application.</p>
            )}
          </section>
        </div>
      )}
    </div>
  );
}

export default App;
