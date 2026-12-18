import { useState, useEffect, useCallback } from 'react';
import { Link } from 'react-router-dom';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Cell,
} from 'recharts';
import client from '../api/client';
import Card from '../components/common/Card';
import Button from '../components/common/Button';
import Badge from '../components/common/Badge';
import Alert from '../components/common/Alert';
import EmptyState from '../components/common/EmptyState';
import LoadingSpinner from '../components/common/LoadingSpinner';

const CLASS_COLORS = {
  needs_revision: '#ef4444',
  needs_practice: '#f59e0b',
  performing_well: '#10b981',
  insufficient_data: '#9ca3af',
};

const BADGE_STATUS_MAP = {
  needs_revision: 'revision',
  needs_practice: 'practice',
  performing_well: 'well',
  insufficient_data: 'insufficient',
};

export default function AnalyticsPage() {
  const [overview, setOverview] = useState(null);
  const [topicsData, setTopicsData] = useState({ topics: [], thresholds: null });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchAnalytics = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [ovRes, topRes] = await Promise.all([
        client.get('/analytics/overview/'),
        client.get('/analytics/topics/'),
      ]);
      setOverview(ovRes.data);
      setTopicsData(topRes.data);
    } catch {
      setError('Failed to load performance analytics.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchAnalytics();
  }, [fetchAnalytics]);

  if (loading) return <LoadingSpinner size="lg" />;

  const topics = topicsData.topics || [];
  const thresholds = topicsData.thresholds || { weak_below: 50, practice_below: 75, min_sample: 3 };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Performance Analytics</h1>
          <p className="text-sm text-gray-500 mt-1">
            Topic accuracy breakdown. Topics require at least {thresholds.min_sample} attempted questions before
            weak-topic classification.
          </p>
        </div>
        <Link to="/study-plan">
          <Button>View Study Plan</Button>
        </Link>
      </div>

      {error && <Alert variant="error" message={error} onClose={() => setError('')} />}

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <Card>
          <p className="text-xs font-medium text-gray-500 uppercase">Quizzes Attempted</p>
          <p className="text-3xl font-bold text-gray-900 mt-1">{overview?.total_quizzes_attempted ?? 0}</p>
        </Card>
        <Card>
          <p className="text-xs font-medium text-gray-500 uppercase">Average Accuracy</p>
          <p className="text-3xl font-bold text-indigo-600 mt-1">{overview?.average_accuracy ?? 0}%</p>
        </Card>
        <Card>
          <p className="text-xs font-medium text-gray-500 uppercase">Topics Tracked</p>
          <p className="text-3xl font-bold text-gray-900 mt-1">{topics.length}</p>
        </Card>
      </div>

      {topics.length === 0 ? (
        <Card>
          <EmptyState
            title="No topic analytics yet"
            description="Complete at least one quiz to visualize your performance across topics."
            actionLabel="Go to Quizzes"
            onAction={() => (window.location.href = '/quizzes')}
          />
        </Card>
      ) : (
        <>
          <Card title="Topic Accuracy Chart (%)">
            <div className="h-80 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={topics} margin={{ top: 10, right: 20, left: 0, bottom: 30 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                  <XAxis
                    dataKey="topic"
                    tick={{ fontSize: 12 }}
                    interval={0}
                    angle={-15}
                    textAnchor="end"
                    height={60}
                  />
                  <YAxis domain={[0, 100]} unit="%" tick={{ fontSize: 12 }} />
                  <Tooltip
                    formatter={(value) => [`${value}%`, 'Accuracy']}
                    labelStyle={{ fontWeight: 600 }}
                  />
                  <Bar dataKey="accuracy" radius={[6, 6, 0, 0]}>
                    {topics.map((entry) => (
                      <Cell
                        key={entry.topic}
                        fill={CLASS_COLORS[entry.classification] || '#6366f1'}
                      />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
            <div className="flex flex-wrap gap-4 text-xs text-gray-600 mt-2">
              <span className="flex items-center gap-1.5">
                <span className="w-3 h-3 rounded bg-red-500 inline-block" /> Needs revision (&lt; {thresholds.weak_below}%)
              </span>
              <span className="flex items-center gap-1.5">
                <span className="w-3 h-3 rounded bg-amber-500 inline-block" /> Needs practice ({thresholds.weak_below}%–{thresholds.practice_below - 1}%)
              </span>
              <span className="flex items-center gap-1.5">
                <span className="w-3 h-3 rounded bg-emerald-500 inline-block" /> Performing well (&ge; {thresholds.practice_below}%)
              </span>
              <span className="flex items-center gap-1.5">
                <span className="w-3 h-3 rounded bg-gray-400 inline-block" /> Not enough data (&lt; {thresholds.min_sample} Qs)
              </span>
            </div>
          </Card>

          <Card title="Topic-Wise Breakdown">
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-gray-200 text-sm">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-4 py-3 text-left font-medium text-gray-500">Topic</th>
                    <th className="px-4 py-3 text-left font-medium text-gray-500">Attempted</th>
                    <th className="px-4 py-3 text-left font-medium text-gray-500">Correct</th>
                    <th className="px-4 py-3 text-left font-medium text-gray-500">Accuracy</th>
                    <th className="px-4 py-3 text-left font-medium text-gray-500">Classification</th>
                    <th className="px-4 py-3 text-left font-medium text-gray-500">Suggested Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-200">
                  {topics.map((t) => (
                    <tr key={t.topic} className="hover:bg-gray-50">
                      <td className="px-4 py-3 font-medium text-gray-900">{t.topic}</td>
                      <td className="px-4 py-3 text-gray-700">{t.attempted_count}</td>
                      <td className="px-4 py-3 text-gray-700">{t.correct_count}</td>
                      <td className="px-4 py-3 font-semibold text-gray-900">{t.accuracy}%</td>
                      <td className="px-4 py-3">
                        <Badge status={BADGE_STATUS_MAP[t.classification]}>
                          {t.classification_label}
                        </Badge>
                      </td>
                      <td className="px-4 py-3 text-gray-600">{t.suggested_action}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </>
      )}
    </div>
  );
}
