import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api, message, RequestError } from "./api";
import type { Job, JobEvent, User } from "./api";

function JobDetail({
  job,
  onUpdate,
  onSessionExpired,
}: {
  job: Job;
  onUpdate: (job: Job) => void;
  onSessionExpired: () => void;
}) {
  const [events, setEvents] = useState<JobEvent[]>([]);
  const [stream, setStream] = useState("");
  const callbacks = useRef({ job, onUpdate, onSessionExpired });

  useEffect(() => {
    callbacks.current = { job, onUpdate, onSessionExpired };
  }, [job, onUpdate, onSessionExpired]);

  useEffect(() => {
    const source = api.events(job.id);
    source.onopen = () => setStream("");
    source.onerror = () => {
      setStream(
        source.readyState === EventSource.CLOSED
          ? "Event stream unavailable. Reload this job to try again."
          : "Reconnecting to live updates…",
      );
    };
    source.addEventListener("session-expired", () => {
      source.close();
      callbacks.current.onSessionExpired();
    });
    source.addEventListener("progress", (received) => {
      const event: JobEvent = JSON.parse(received.data);
      setEvents((previous) =>
        previous.some((item) => item.sequence === event.sequence)
          ? previous
          : [...previous, event],
      );
      const current = callbacks.current;
      current.onUpdate({
        ...current.job,
        state: event.state,
        progress: event.progress,
        attempts: event.attempt,
        result_digest: event.result_digest,
        error_code: event.error_code,
      });
      if (event.state === "succeeded" || event.state === "failed")
        source.close();
    });
    return () => source.close();
  }, [job.id]);

  return (
    <section className="detail" aria-labelledby="detail-title">
      <div className="section-heading">
        <h2 id="detail-title">Checksum job</h2>
        <span className="state">{job.state}</span>
      </div>
      <p className="job-id">{job.id}</p>
      <div className="progress-heading">
        <label htmlFor="job-progress">Progress</label>
        <span>{job.progress}%</span>
      </div>
      <progress id="job-progress" max={100} value={job.progress}>
        {job.progress}%
      </progress>
      {job.result_digest && (
        <div className="digest">
          <span>SHA-256 digest</span>
          <code>{job.result_digest}</code>
        </div>
      )}
      {job.error_code && (
        <p role="alert" className="error">
          Job failed ({job.error_code}).
        </p>
      )}
      {stream && <p role="status">{stream}</p>}
      <h3>Progress events</h3>
      {events.length ? (
        <ol className="events">
          {events.map((event) => (
            <li key={event.sequence}>
              <span>{event.state}</span>
              <span>
                Attempt {event.attempt} · {event.progress}%
              </span>
            </li>
          ))}
        </ol>
      ) : (
        <p className="hint">Waiting for events…</p>
      )}
    </section>
  );
}

export function Jobs({
  user,
  onSessionExpired,
}: {
  user: User;
  onSessionExpired: () => void;
}) {
  const { id } = useParams();
  const navigate = useNavigate();
  const [jobs, setJobs] = useState<Job[] | null>(null);
  const [selected, setSelected] = useState<Job | null>(null);
  const [failure, setFailure] = useState("");
  const [busy, setBusy] = useState(false);
  const key = useRef<string | null>(null);
  const expire = useRef(onSessionExpired);

  useEffect(() => {
    expire.current = onSessionExpired;
  }, [onSessionExpired]);

  useEffect(() => {
    let active = true;
    api
      .jobs()
      .then((items) => {
        if (active) setJobs(items);
      })
      .catch((error: unknown) => {
        if (!active) return;
        if (error instanceof RequestError && error.status === 401)
          expire.current();
        else setFailure(message(error));
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    let active = true;
    if (id) {
      api
        .job(id)
        .then((job) => {
          if (active) setSelected(job);
        })
        .catch((error: unknown) => {
          if (!active) return;
          if (error instanceof RequestError && error.status === 401)
            expire.current();
          else setFailure(message(error));
        });
    }
    return () => {
      active = false;
    };
  }, [id]);

  function update(job: Job) {
    setSelected(job);
    setJobs(
      (current) =>
        current && current.map((item) => (item.id === job.id ? job : item)),
    );
  }

  async function start() {
    setFailure("");
    setBusy(true);
    key.current ??= crypto.randomUUID();
    try {
      const job = await api.start(key.current);
      key.current = null;
      setJobs((current) => [
        job,
        ...(current ?? []).filter((item) => item.id !== job.id),
      ]);
      navigate("/jobs/" + job.id);
    } catch (error) {
      if (error instanceof RequestError && error.status === 401)
        expire.current();
      else setFailure(message(error));
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="workspace">
      <div className="page-heading">
        <div>
          <h1>Jobs</h1>
          <p>
            Run a checksum job to verify background processing and live
            progress.
          </p>
        </div>
        {user.role === "member" && (
          <button
            type="button"
            onClick={() => void start()}
            disabled={busy || jobs === null}
          >
            {busy ? "Starting…" : "Run checksum job"}
          </button>
        )}
      </div>
      {failure && (
        <p className="error" role="alert">
          {failure}
        </p>
      )}
      <div className="job-layout">
        <section className="history" aria-labelledby="history-title">
          <h2 id="history-title">Recent jobs</h2>
          {jobs === null ? (
            !failure && <p role="status">Loading jobs…</p>
          ) : jobs.length === 0 ? (
            <p className="hint">No jobs yet.</p>
          ) : (
            <ul>
              {jobs.map((job) => (
                <li key={job.id}>
                  <Link
                    to={"/jobs/" + job.id}
                    aria-current={job.id === id ? "page" : undefined}
                    onClick={() => setFailure("")}
                  >
                    <span>
                      Checksum job <small>{job.id.slice(0, 8)}</small>
                    </span>
                    <span className="state">{job.state}</span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </section>
        {id &&
          (selected?.id === id ? (
            <JobDetail
              key={id}
              job={selected}
              onUpdate={update}
              onSessionExpired={onSessionExpired}
            />
          ) : (
            !failure && <p role="status">Loading job…</p>
          ))}
      </div>
    </main>
  );
}
