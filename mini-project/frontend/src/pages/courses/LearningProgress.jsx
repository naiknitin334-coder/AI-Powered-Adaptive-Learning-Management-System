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
  Legend,
} from 'recharts';
import courseApi from '../../api/courseApi';
import CoursesSubNav from '../../components/courses/CoursesSubNav';
import CourseProgress from '../../components/courses/CourseProgress';
import Badge from '../../components/common/Badge';
import Button from '../../components/common/Button';
import Card from '../../components/common/Card';
import Alert from '../../components/common/Alert';
import EmptyState from '../../components/common/EmptyState';
import { PageSkeleton } from '../../components/common/Skeleton';

export default function LearningProgress() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchProgress = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const res = await courseApi.getMyLearningProgress();
      setData(res.data);
    } catch {
      setError('Failed to load learning progress.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchProgress();
  }, [fetchProgress]);

  if (loading) {
    return (
      <div className="space-y-6">
        <CoursesSubNav />
        <PageSkeleton rows={3} />
      </div>
    );
  }

  const courses = data?.courses || [];
  const chartData = courses.map((c) => ({
    name: c.course_title.length > 22 ? `${c.course_title.slice(0, 22)}...` : c.course_title,
    Completion: c.completion_percentage,
    QuizAccuracy: c.average_quiz_accuracy ?? 0,
  }));

  return (
    <div className="space-y-6">
      <CoursesSubNav />

      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Learning Progress</h1>
          <p className="text-sm text-slate-500 mt-1">
            Track overall lesson completion, module milestones, and course-wise quiz performance.
          </p>
        </div>
        <Link to="/analytics">
          <Button variant="outline" size="sm">
            Topic Analytics &rarr;
          </Button>
        </Link>
      </div>

      {error && <Alert variant="error" message={error} onClose={() => setError('')} />}

      <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
        <Card>
          <p className="text-xs font-medium text-slate-500 uppercase">Enrolled Courses</p>
          <p className="text-3xl font-bold text-slate-900 mt-1">{data?.total_enrolled ?? 0}</p>
        </Card>
        <Card>
          <p className="text-xs font-medium text-slate-500 uppercase">Completed Courses</p>
          <p className="text-3xl font-bold text-emerald-600 mt-1">{data?.completed_courses ?? 0}</p>
        </Card>
        <Card>
          <p className="text-xs font-medium text-slate-500 uppercase">Module Milestones</p>
          <p className="text-3xl font-bold text-slate-900 mt-1">
            {data?.total_completed_modules ?? 0}
            <span className="text-base font-normal text-slate-400">
              /{data?.total_modules_across_enrolled ?? 0}
            </span>
          </p>
        </Card>
        <Card>
          <p className="text-xs font-medium text-slate-500 uppercase">Lessons Completed</p>
          <p className="text-3xl font-bold text-slate-900 mt-1">
            {data?.total_lessons_completed ?? 0}
            <span className="text-base font-normal text-slate-400">
              /{data?.total_lessons_across_enrolled ?? 0}
            </span>
          </p>
        </Card>
        <Card>
          <p className="text-xs font-medium text-slate-500 uppercase">Overall Completion</p>
          <p className="text-3xl font-bold text-indigo-600 mt-1">
            {data?.overall_completion_percentage ?? 0}%
          </p>
        </Card>
      </div>

      {courses.length === 0 ? (
        <Card>
          <EmptyState
            title="No course progress recorded yet"
            description="Enroll in a course and complete lessons or quizzes to track your progress and module milestones here."
            actionLabel="Explore Courses"
            onAction={() => (window.location.href = '/courses')}
          />
        </Card>
      ) : (
        <>
          <Card title="Course Completion vs. Quiz Accuracy (%)">
            <div className="h-80 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData} margin={{ top: 10, right: 20, left: 0, bottom: 30 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                  <XAxis dataKey="name" tick={{ fontSize: 12 }} interval={0} angle={-12} textAnchor="end" height={60} />
                  <YAxis domain={[0, 100]} unit="%" tick={{ fontSize: 12 }} />
                  <Tooltip formatter={(val) => `${val}%`} />
                  <Legend />
                  <Bar dataKey="Completion" fill="#4f46e5" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="QuizAccuracy" fill="#10b981" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Card>

          <Card title="Course Breakdown & Module Milestones">
            <div className="divide-y divide-slate-200">
              {courses.map((c) => (
                <div key={c.course_id} className="py-5 first:pt-0 last:pb-0 space-y-3">
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                    <div>
                      <div className="flex items-center gap-2 flex-wrap">
                        <Link
                          to={`/courses/${c.course_id}`}
                          className="text-base font-bold text-slate-900 hover:text-indigo-600"
                        >
                          {c.course_title}
                        </Link>
                        <Badge status={c.status === 'completed' ? 'completed' : 'in_progress'}>
                          {c.status.replace('_', ' ')}
                        </Badge>
                      </div>
                      <p className="text-xs text-slate-500 mt-0.5">
                        {c.category} · Modules: {c.completed_modules ?? 0}/{c.total_modules ?? 0} · Quiz attempts: {c.quiz_attempts_count}
                        {c.average_quiz_accuracy !== null && ` · Avg quiz accuracy: ${c.average_quiz_accuracy}%`}
                      </p>
                    </div>

                    <Link
                      to={
                        c.resume_lesson_id
                          ? `/courses/${c.course_id}/learn?lesson=${c.resume_lesson_id}`
                          : `/courses/${c.course_id}/learn`
                      }
                    >
                      <Button size="sm" variant="outline" className="rounded-xl">
                        {c.status === 'completed' ? 'Review Course' : 'Continue Learning →'}
                      </Button>
                    </Link>
                  </div>

                  <CourseProgress
                    completedLessons={c.completed_lessons}
                    totalLessons={c.total_lessons}
                    percentage={c.completion_percentage}
                    compact
                  />

                  {c.module_milestones?.length > 0 && (
                    <div className="flex flex-wrap gap-2 pt-1">
                      {c.module_milestones.map((m) => (
                        <div
                          key={m.id}
                          className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl border text-xs font-medium ${
                            m.is_completed
                              ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
                              : 'bg-slate-50 border-slate-200 text-slate-600'
                          }`}
                        >
                          {m.is_completed ? (
                            <span className="text-emerald-600 font-bold">✓</span>
                          ) : (
                            <span className="w-2 h-2 rounded-full bg-slate-300" />
                          )}
                          <span>M{m.order}: {m.title}</span>
                          <span className="opacity-75">({m.completed_lessons}/{m.total_lessons})</span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </Card>
        </>
      )}
    </div>
  );
}
