import { useState, useEffect, useCallback, useRef } from 'react';
import { useLocation, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import client from '../api/client';
import Card from '../components/common/Card';
import Button from '../components/common/Button';
import Alert from '../components/common/Alert';
import Badge from '../components/common/Badge';
import LoadingSpinner from '../components/common/LoadingSpinner';
import Modal from '../components/common/Modal';

function formatClock(totalSeconds) {
  const s = Math.max(0, totalSeconds);
  const mins = Math.floor(s / 60);
  const secs = s % 60;
  return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
}

export default function QuizAttemptPage() {
  const { id } = useParams();
  const [searchParams] = useSearchParams();
  const location = useLocation();
  const navigate = useNavigate();

  const [attempt, setAttempt] = useState(null);
  const [questions, setQuestions] = useState([]);
  const [answers, setAnswers] = useState({});
  const [currentIndex, setCurrentIndex] = useState(0);
  const [remainingSeconds, setRemainingSeconds] = useState(0);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);
  const [error, setError] = useState('');

  const submittedRef = useRef(false);
  const answersRef = useRef(answers);

  useEffect(() => {
    answersRef.current = answers;
  }, [answers]);

  useEffect(() => {
    let active = true;
    async function loadAttempt() {
      setLoading(true);
      setError('');
      try {
        const forceNew = searchParams.get('retake') === '1';
        const res = await client.post(`/quizzes/${id}/start/`, { force_new: forceNew });
        if (!active) return;
        const data = res.data;
        setAttempt(data);
        setQuestions(data.questions || []);
        setRemainingSeconds(data.remaining_seconds ?? data.duration_seconds ?? 900);

        const saved = localStorage.getItem(`quiz_attempt_${data.id}`);
        if (saved) {
          try {
            setAnswers(JSON.parse(saved));
          } catch {
            setAnswers({});
          }
        }
      } catch (err) {
        if (active) {
          setError(err.response?.data?.detail || 'Unable to start quiz attempt.');
        }
      } finally {
        if (active) setLoading(false);
      }
    }
    loadAttempt();
    return () => {
      active = false;
    };
  }, [id, searchParams]);

  const submitAttempt = useCallback(
    async (isExpired = false) => {
      if (!attempt || submittedRef.current) return;
      submittedRef.current = true;
      setSubmitting(true);
      setShowConfirm(false);
      setError('');

      try {
        await client.post(`/attempts/${attempt.id}/submit/`, {
          answers: answersRef.current,
          expired: isExpired,
        });
        localStorage.removeItem(`quiz_attempt_${attempt.id}`);
        navigate(`/attempts/${attempt.id}/result`, { replace: true });
      } catch (err) {
        submittedRef.current = false;
        setError(err.response?.data?.detail || 'Failed to submit quiz. Please retry.');
        setSubmitting(false);
      }
    },
    [attempt, navigate]
  );

  // Countdown timer
  const isAttemptReady = Boolean(attempt && !loading);
  useEffect(() => {
    if (!isAttemptReady) return;

    const timer = setInterval(() => {
      setRemainingSeconds((prev) => {
        if (prev <= 1) {
          clearInterval(timer);
          submitAttempt(true);
          return 0;
        }
        return prev - 1;
      });
    }, 1000);

    return () => clearInterval(timer);
  }, [isAttemptReady, submitAttempt]);

  const handleSelectOption = (questionId, optionKey) => {
    const next = { ...answers, [questionId]: optionKey };
    setAnswers(next);
    if (attempt) {
      localStorage.setItem(`quiz_attempt_${attempt.id}`, JSON.stringify(next));
    }
  };

  if (loading) return <LoadingSpinner size="lg" />;

  if (error && !attempt) {
    return (
      <div className="space-y-4">
        <Alert variant="error" message={error} />
        <Button variant="secondary" onClick={() => navigate('/quizzes')}>
          Back to Quizzes
        </Button>
      </div>
    );
  }

  const currentQuestion = questions[currentIndex];
  const answeredCount = questions.filter((q) => Boolean(answers[q.id])).length;
  const unansweredCount = questions.length - answeredCount;
  const usedFallback = location.state?.usedFallback;

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Header & Timer */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4 sm:p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-gray-900">{attempt.quiz_title}</h1>
          <p className="text-sm text-gray-500 mt-0.5">
            {attempt.material_title} · Question {currentIndex + 1} of {questions.length} ·{' '}
            {answeredCount} answered
          </p>
        </div>
        <div className="flex items-center gap-3">
          <div
            className={`px-4 py-2 rounded-lg font-mono text-lg font-bold border ${
              remainingSeconds <= 60
                ? 'bg-red-50 border-red-200 text-red-700 animate-pulse'
                : 'bg-indigo-50 border-indigo-200 text-indigo-700'
            }`}
          >
            {formatClock(remainingSeconds)}
          </div>
          <Button onClick={() => setShowConfirm(true)} loading={submitting}>
            Submit Quiz
          </Button>
        </div>
      </div>

      {usedFallback && (
        <Alert
          variant="warning"
          message="Generated with local offline development fallback because GEMINI_API_KEY is not configured."
        />
      )}
      {error && <Alert variant="error" message={error} onClose={() => setError('')} />}

      {/* Question Card */}
      {currentQuestion && (
        <Card>
          <div className="space-y-6">
            <div className="flex items-center justify-between gap-2 flex-wrap">
              <span className="text-sm font-medium text-indigo-600">
                Question {currentIndex + 1} of {questions.length}
              </span>
              <div className="flex items-center gap-2">
                <Badge status="processing">{currentQuestion.topic}</Badge>
                <Badge status={currentQuestion.difficulty}>{currentQuestion.difficulty}</Badge>
              </div>
            </div>

            <h2 className="text-lg font-semibold text-gray-900 leading-relaxed">
              {currentQuestion.question_text}
            </h2>

            <div className="space-y-3">
              {['A', 'B', 'C', 'D'].map((key) => {
                const isSelected = answers[currentQuestion.id] === key;
                return (
                  <button
                    key={key}
                    type="button"
                    onClick={() => handleSelectOption(currentQuestion.id, key)}
                    className={`w-full text-left p-4 rounded-xl border-2 transition-all flex items-start gap-3 ${
                      isSelected
                        ? 'border-indigo-600 bg-indigo-50 text-indigo-950'
                        : 'border-gray-200 hover:border-indigo-300 hover:bg-gray-50 text-gray-800'
                    }`}
                  >
                    <span
                      className={`w-7 h-7 rounded-full flex items-center justify-center text-sm font-bold shrink-0 ${
                        isSelected
                          ? 'bg-indigo-600 text-white'
                          : 'bg-gray-100 text-gray-600'
                      }`}
                    >
                      {key}
                    </span>
                    <span className="text-sm sm:text-base pt-0.5">
                      {currentQuestion.options?.[key]}
                    </span>
                  </button>
                );
              })}
            </div>

            {/* Navigation */}
            <div className="flex items-center justify-between pt-4 border-t border-gray-200">
              <Button
                variant="secondary"
                disabled={currentIndex === 0}
                onClick={() => setCurrentIndex((i) => Math.max(0, i - 1))}
              >
                Previous
              </Button>
              {currentIndex < questions.length - 1 ? (
                <Button onClick={() => setCurrentIndex((i) => Math.min(questions.length - 1, i + 1))}>
                  Next Question
                </Button>
              ) : (
                <Button onClick={() => setShowConfirm(true)}>Finish & Submit</Button>
              )}
            </div>
          </div>
        </Card>
      )}

      {/* Question Navigator */}
      <Card title="Question Navigator">
        <div className="flex flex-wrap gap-2">
          {questions.map((q, idx) => {
            const isAnswered = Boolean(answers[q.id]);
            const isCurrent = idx === currentIndex;
            return (
              <button
                key={q.id}
                type="button"
                onClick={() => setCurrentIndex(idx)}
                className={`w-10 h-10 rounded-lg text-sm font-semibold border transition-colors ${
                  isCurrent
                    ? 'ring-2 ring-indigo-600 border-indigo-600 bg-indigo-600 text-white'
                    : isAnswered
                    ? 'bg-green-50 border-green-300 text-green-800'
                    : 'bg-gray-50 border-gray-200 text-gray-600 hover:bg-gray-100'
                }`}
              >
                {idx + 1}
              </button>
            );
          })}
        </div>
        <p className="text-xs text-gray-500 mt-3">
          Green = Answered ({answeredCount}) · Gray = Unanswered ({unansweredCount})
        </p>
      </Card>

      <Modal isOpen={showConfirm} onClose={() => setShowConfirm(false)} title="Submit Quiz">
        <p className="text-sm text-gray-600 mb-4">
          You have answered <span className="font-semibold text-gray-900">{answeredCount}</span> of{' '}
          <span className="font-semibold text-gray-900">{questions.length}</span> questions.
          {unansweredCount > 0 && (
            <span className="text-amber-700 block mt-1">
              {unansweredCount} question(s) remain unanswered and will receive 0 marks.
            </span>
          )}
        </p>
        <div className="flex justify-end gap-3">
          <Button variant="secondary" onClick={() => setShowConfirm(false)} disabled={submitting}>
            Continue Quiz
          </Button>
          <Button onClick={() => submitAttempt(false)} loading={submitting}>
            Confirm Submit
          </Button>
        </div>
      </Modal>
    </div>
  );
}
