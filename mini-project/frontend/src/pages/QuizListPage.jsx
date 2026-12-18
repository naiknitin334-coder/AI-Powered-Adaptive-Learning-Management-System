import { useState, useEffect, useCallback } from 'react';
import { Link } from 'react-router-dom';
import client from '../api/client';
import Card from '../components/common/Card';
import Button from '../components/common/Button';
import Badge from '../components/common/Badge';
import Alert from '../components/common/Alert';
import EmptyState from '../components/common/EmptyState';
import LoadingSpinner from '../components/common/LoadingSpinner';

export default function QuizListPage() {
  const [quizzes, setQuizzes] = useState([]);
  const [attempts, setAttempts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [downloadingId, setDownloadingId] = useState(null);
  const [error, setError] = useState('');

  const fetchData = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [quizRes, attemptRes] = await Promise.all([
        client.get('/quizzes/'),
        client.get('/attempts/'),
      ]);
      setQuizzes(quizRes.data);
      setAttempts(attemptRes.data);
    } catch {
      setError('Failed to load quizzes and attempt history.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const handleDownloadCertificate = async (attemptId) => {
    setDownloadingId(attemptId);
    setError('');
    try {
      const response = await client.get(
        `/attempts/${attemptId}/certificate/download/`,
        { responseType: 'blob' }
      );
      const blob = new Blob([response.data], { type: 'application/pdf' });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `quiz-certificate-${attemptId}.pdf`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch {
      setError('Failed to download certificate.');
    } finally {
      setDownloadingId(null);
    }
  };

  if (loading) return <LoadingSpinner size="lg" />;

  return (
    <div className="space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Quizzes & History</h1>
          <p className="text-sm text-gray-500 mt-1">
            Attempt AI-generated quizzes from your materials and review past results.
          </p>
        </div>
        <Link to="/materials">
          <Button>Generate New Quiz</Button>
        </Link>
      </div>

      {error && <Alert variant="error" message={error} onClose={() => setError('')} />}

      <Card title={`Your Quizzes (${quizzes.length})`}>
        {quizzes.length === 0 ? (
          <EmptyState
            title="No quizzes generated yet"
            description="Upload a text-based PDF in Study Materials and generate your first quiz."
            actionLabel="Go to Materials"
            onAction={() => (window.location.href = '/materials')}
          />
        ) : (
          <div className="divide-y divide-gray-200">
            {quizzes.map((quiz) => (
              <div
                key={quiz.id}
                className="py-4 first:pt-0 last:pb-0 flex flex-col sm:flex-row sm:items-center justify-between gap-4"
              >
                <div>
                  <div className="flex items-center gap-2 flex-wrap">
                    <h3 className="text-base font-semibold text-gray-900">{quiz.title}</h3>
                    <Badge status={quiz.difficulty === 'mixed' ? 'processing' : quiz.difficulty}>
                      {quiz.difficulty}
                    </Badge>
                  </div>
                  <p className="text-xs text-gray-500 mt-1">
                    Source: {quiz.material_title} · {quiz.question_count} questions ·{' '}
                    {Math.round(quiz.duration_seconds / 60)} min
                    {quiz.latest_attempt && (
                      <> · Last score: {quiz.latest_attempt.score}/{quiz.latest_attempt.total_marks} ({quiz.latest_attempt.accuracy}%)</>
                    )}
                  </p>
                </div>

                <div className="flex items-center gap-2 shrink-0">
                  {quiz.latest_attempt && (
                    <Link to={`/attempts/${quiz.latest_attempt.id}/result`}>
                      <Button variant="outline" size="sm">
                        Last Result
                      </Button>
                    </Link>
                  )}
                  <Link to={`/quizzes/${quiz.id}/attempt${quiz.attempt_count > 0 ? '?retake=1' : ''}`}>
                    <Button size="sm">
                      {quiz.attempt_count > 0 ? 'Retake Quiz' : 'Start Quiz'}
                    </Button>
                  </Link>
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>

      <Card title={`Attempt History (${attempts.length})`}>
        {attempts.length === 0 ? (
          <EmptyState
            title="No quiz attempts yet"
            description="Complete a quiz above to see your score history and answer reviews."
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200 text-sm">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-4 py-3 text-left font-medium text-gray-500">Quiz</th>
                  <th className="px-4 py-3 text-left font-medium text-gray-500">Status</th>
                  <th className="px-4 py-3 text-left font-medium text-gray-500">Score</th>
                  <th className="px-4 py-3 text-left font-medium text-gray-500">Accuracy</th>
                  <th className="px-4 py-3 text-left font-medium text-gray-500">Date</th>
                  <th className="px-4 py-3 text-right font-medium text-gray-500">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-200">
                {attempts.map((attempt) => (
                  <tr key={attempt.id} className="hover:bg-gray-50">
                    <td className="px-4 py-3 font-medium text-gray-900">{attempt.quiz_title}</td>
                    <td className="px-4 py-3">
                      <Badge status={attempt.status}>{attempt.status.replace('_', ' ')}</Badge>
                    </td>
                    <td className="px-4 py-3 text-gray-700">
                      {attempt.status === 'in_progress'
                        ? '—'
                        : `${attempt.score} / ${attempt.total_marks}`}
                    </td>
                    <td className="px-4 py-3 text-gray-700">
                      {attempt.status === 'in_progress' ? '—' : `${attempt.accuracy}%`}
                    </td>
                    <td className="px-4 py-3 text-gray-500">
                      {new Date(attempt.submitted_at || attempt.started_at).toLocaleString()}
                    </td>
                    <td className="px-4 py-3 text-right">
                      {attempt.status === 'in_progress' ? (
                        <Link to={`/quizzes/${attempt.quiz}/attempt`}>
                          <Button size="sm">Resume</Button>
                        </Link>
                      ) : (
                        <div className="inline-flex items-center gap-2">
                          {attempt.has_certificate && (
                            <Button
                              size="sm"
                              variant="secondary"
                              loading={downloadingId === attempt.id}
                              onClick={() => handleDownloadCertificate(attempt.id)}
                            >
                              Certificate
                            </Button>
                          )}
                          <Link to={`/attempts/${attempt.id}/result`}>
                            <Button variant="outline" size="sm">
                              Review
                            </Button>
                          </Link>
                        </div>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
