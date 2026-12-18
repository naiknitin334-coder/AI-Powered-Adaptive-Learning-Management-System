import { useState, useEffect, useCallback } from 'react';
import { Link, useParams } from 'react-router-dom';
import client from '../api/client';
import Card from '../components/common/Card';
import Button from '../components/common/Button';
import Alert from '../components/common/Alert';
import Badge from '../components/common/Badge';
import CertificateCard from '../components/common/CertificateCard';
import LoadingSpinner from '../components/common/LoadingSpinner';

export default function QuizResultPage() {
  const { attemptId, id } = useParams();
  const targetId = attemptId || id;
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchResult = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const res = await client.get(`/attempts/${targetId}/`);
      setResult(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load quiz result.');
    } finally {
      setLoading(false);
    }
  }, [targetId]);

  useEffect(() => {
    fetchResult();
  }, [fetchResult]);

  if (loading) return <LoadingSpinner size="lg" />;

  if (error && !result) {
    return (
      <div className="space-y-4">
        <Alert variant="error" message={error || 'Result not found.'} />
        <Link to="/quizzes">
          <Button variant="secondary">Back to Quizzes</Button>
        </Link>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <Link to="/quizzes" className="text-sm text-indigo-600 hover:text-indigo-700 font-medium">
            &larr; Back to Quizzes
          </Link>
          <div className="flex items-center gap-3 mt-1 flex-wrap">
            <h1 className="text-2xl font-bold text-gray-900">{result.quiz_title} — Results</h1>
            <Badge status={result.status}>{result.status}</Badge>
          </div>
          <p className="text-sm text-gray-500 mt-1">
            Submitted {result.submitted_at ? new Date(result.submitted_at).toLocaleString() : 'N/A'}
          </p>
        </div>

        <div className="flex items-center gap-2">
          <Link to={`/quizzes/${result.quiz}/attempt?retake=1`}>
            <Button variant="outline">Retake Quiz</Button>
          </Link>
          <Link to="/analytics">
            <Button>View Analytics</Button>
          </Link>
        </div>
      </div>

      {error && <Alert variant="error" message={error} onClose={() => setError('')} />}

      {/* Summary metrics */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <Card>
          <p className="text-xs font-medium text-gray-500 uppercase">Score</p>
          <p className="text-3xl font-bold text-indigo-600 mt-1">
            {result.score} / {result.total_marks}
          </p>
        </Card>
        <Card>
          <p className="text-xs font-medium text-gray-500 uppercase">Percentage</p>
          <p className="text-3xl font-bold text-gray-900 mt-1">{result.accuracy}%</p>
        </Card>
        <Card>
          <p className="text-xs font-medium text-gray-500 uppercase">Correct / Wrong</p>
          <p className="text-2xl font-bold text-gray-900 mt-1">
            <span className="text-green-600">{result.correct_count}</span> /{' '}
            <span className="text-red-600">{result.incorrect_count}</span>
          </p>
        </Card>
        <Card>
          <p className="text-xs font-medium text-gray-500 uppercase">Unanswered</p>
          <p className="text-3xl font-bold text-gray-700 mt-1">{result.unanswered_count}</p>
        </Card>
      </div>

      {/* Certificate Section (only shown when student earns passing marks) */}
      {result.status !== 'in_progress' && result.certificate && (
        <CertificateCard certificate={result.certificate} onError={setError} />
      )}

      {/* Answer Review */}
      <Card title="Answer Review & Explanations">
        {!result.review ? (
          <Alert variant="warning" message="This quiz attempt has not been submitted yet." />
        ) : (
          <div className="space-y-6">
            {result.review.map((item) => (
              <div
                key={item.question_id}
                className={`p-5 rounded-xl border ${
                  item.is_correct
                    ? 'border-green-200 bg-green-50/40'
                    : item.selected_option
                    ? 'border-red-200 bg-red-50/40'
                    : 'border-gray-200 bg-gray-50/60'
                }`}
              >
                <div className="flex items-start justify-between gap-3 flex-wrap mb-3">
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-gray-900">Q{item.position}.</span>
                    <Badge status={item.is_correct ? 'completed' : item.selected_option ? 'failed' : 'insufficient'}>
                      {item.is_correct ? 'Correct' : item.selected_option ? 'Incorrect' : 'Unanswered'}
                    </Badge>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge status="processing">{item.topic}</Badge>
                    <Badge status={item.difficulty}>{item.difficulty}</Badge>
                  </div>
                </div>

                <p className="text-base font-medium text-gray-900 mb-3">{item.question_text}</p>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 mb-4">
                  {['A', 'B', 'C', 'D'].map((key) => {
                    const isCorrectOpt = item.correct_option === key;
                    const isUserSelected = item.selected_option === key;

                    let style = 'border-gray-200 bg-white text-gray-700';
                    if (isCorrectOpt) {
                      style = 'border-green-500 bg-green-100 text-green-900 font-medium';
                    } else if (isUserSelected && !isCorrectOpt) {
                      style = 'border-red-400 bg-red-100 text-red-900';
                    }

                    return (
                      <div key={key} className={`p-3 rounded-lg border text-sm flex items-start gap-2 ${style}`}>
                        <span className="font-bold">{key}.</span>
                        <span>{item.options?.[key]}</span>
                      </div>
                    );
                  })}
                </div>

                <div className="bg-white/90 rounded-lg p-3 border border-gray-200 text-sm text-gray-700">
                  <span className="font-semibold text-gray-900">Explanation: </span>
                  {item.explanation}
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}
