import { useState, useEffect, useCallback } from 'react';
import courseApi from '../api/courseApi';
import CoursesSubNav from '../components/courses/CoursesSubNav';
import Card from '../components/common/Card';
import Button from '../components/common/Button';
import Input from '../components/common/Input';
import Badge from '../components/common/Badge';
import Alert from '../components/common/Alert';
import EmptyState from '../components/common/EmptyState';
import LoadingSpinner from '../components/common/LoadingSpinner';
import Modal from '../components/common/Modal';

const PLATFORMS = ['All', 'Coursera', 'edX', 'NPTEL', 'Udemy', 'freeCodeCamp', 'MIT OCW', 'Khan Academy'];
const CUSTOM_PLATFORM_OPTIONS = ['Coursera', 'Udemy', 'edX', 'NPTEL', 'freeCodeCamp', 'Khan Academy', 'MIT OCW', 'YouTube', 'Other'];

const ENROLLMENT_BADGE = {
  enrolled: 'uploaded',
  in_progress: 'processing',
  completed: 'completed',
};

export default function CoursesPage() {
  const [enrollments, setEnrollments] = useState([]);
  const [catalog, setCatalog] = useState([]);
  const [loading, setLoading] = useState(true);
  const [platformFilter, setPlatformFilter] = useState('All');
  const [searchQuery, setSearchQuery] = useState('');
  const [enrollingId, setEnrollingId] = useState(null);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  // Custom enroll modal state
  const [showCustomModal, setShowCustomModal] = useState(false);
  const [customSaving, setCustomSaving] = useState(false);
  const [customForm, setCustomForm] = useState({
    title: '',
    platformSelect: 'Coursera',
    customPlatform: '',
    course_url: '',
    category: '',
    instructor: '',
    notes: '',
  });

  // Unenroll confirmation modal
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const fetchData = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [enrollRes, catRes] = await Promise.all([
        courseApi.getExternalEnrollments(),
        courseApi.getExternalCatalog(),
      ]);
      setEnrollments(enrollRes.data || []);
      setCatalog(catRes.data || []);
    } catch {
      setError('Failed to load courses. Please try again.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const handleCatalogEnroll = async (course) => {
    setEnrollingId(course.id);
    setError('');
    setSuccess('');
    try {
      const res = await courseApi.createExternalEnrollment({ catalog_course_id: course.id });
      setEnrollments((prev) => [res.data, ...prev]);
      setCatalog((prev) =>
        prev.map((c) => (c.id === course.id ? { ...c, is_enrolled: true } : c))
      );
      setSuccess(`Enrolled in "${course.title}" (${course.platform}).`);
    } catch (err) {
      setError(err.response?.data?.detail || 'Could not enroll in this course.');
    } finally {
      setEnrollingId(null);
    }
  };

  const handleCustomEnroll = async (e) => {
    e.preventDefault();
    setError('');
    setSuccess('');

    const platform =
      customForm.platformSelect === 'Other'
        ? customForm.customPlatform.trim()
        : customForm.platformSelect;

    if (!customForm.title.trim() || !platform || !customForm.course_url.trim()) {
      setError('Course title, platform, and URL are required.');
      return;
    }

    setCustomSaving(true);
    try {
      const res = await courseApi.createExternalEnrollment({
        title: customForm.title.trim(),
        platform,
        course_url: customForm.course_url.trim(),
        category: customForm.category.trim(),
        instructor: customForm.instructor.trim(),
        notes: customForm.notes.trim(),
      });
      setEnrollments((prev) => [res.data, ...prev]);
      setShowCustomModal(false);
      setCustomForm({
        title: '',
        platformSelect: 'Coursera',
        customPlatform: '',
        course_url: '',
        category: '',
        instructor: '',
        notes: '',
      });
      setSuccess(`Enrolled in "${res.data.title}" (${res.data.platform}).`);
    } catch (err) {
      const data = err.response?.data;
      if (data && typeof data === 'object') {
        setError(Object.values(data).flat().join(' ') || 'Failed to enroll.');
      } else {
        setError('Failed to enroll in course.');
      }
    } finally {
      setCustomSaving(false);
    }
  };

  const handleProgressUpdate = async (enrollmentId, nextProgress) => {
    setError('');
    try {
      const res = await courseApi.updateExternalEnrollment(enrollmentId, {
        progress_percent: Number(nextProgress),
      });
      setEnrollments((prev) =>
        prev.map((item) => (item.id === enrollmentId ? res.data : item))
      );
    } catch {
      setError('Failed to update course progress.');
    }
  };

  const handleUnenroll = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    setError('');
    try {
      await courseApi.deleteExternalEnrollment(deleteTarget.id);
      setEnrollments((prev) => prev.filter((item) => item.id !== deleteTarget.id));
      if (deleteTarget.catalog_course) {
        setCatalog((prev) =>
          prev.map((c) =>
            c.id === deleteTarget.catalog_course ? { ...c, is_enrolled: false } : c
          )
        );
      }
      setSuccess(`Unenrolled from "${deleteTarget.title}".`);
      setDeleteTarget(null);
    } catch {
      setError('Failed to remove course enrollment.');
    } finally {
      setDeleting(false);
    }
  };

  const filteredCatalog = catalog.filter((course) => {
    const matchesPlatform =
      platformFilter === 'All' ||
      course.platform.toLowerCase() === platformFilter.toLowerCase();
    const q = searchQuery.trim().toLowerCase();
    const matchesSearch =
      !q ||
      course.title.toLowerCase().includes(q) ||
      course.category.toLowerCase().includes(q) ||
      course.platform.toLowerCase().includes(q) ||
      course.instructor.toLowerCase().includes(q);
    return matchesPlatform && matchesSearch;
  });

  if (loading) return <LoadingSpinner size="lg" />;

  return (
    <div className="space-y-8">
      <CoursesSubNav />
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Course Enrollments</h1>
          <p className="text-sm text-gray-500 mt-1">
            Enroll in courses from Coursera, edX, NPTEL, Udemy, freeCodeCamp, YouTube, or any online platform.
          </p>
        </div>
        <Button onClick={() => setShowCustomModal(true)}>+ Enroll Custom Course</Button>
      </div>

      {error && <Alert variant="error" message={error} onClose={() => setError('')} />}
      {success && <Alert variant="success" message={success} onClose={() => setSuccess('')} />}

      {/* My Enrolled Courses */}
      <Card title={`My Enrolled Courses (${enrollments.length})`}>
        {enrollments.length === 0 ? (
          <EmptyState
            title="No courses enrolled yet"
            description="Browse the online platforms below or click '+ Enroll Custom Course' to track any online course."
            actionLabel="+ Enroll Custom Course"
            onAction={() => setShowCustomModal(true)}
          />
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {enrollments.map((item) => (
              <div
                key={item.id}
                className="p-4 rounded-xl border border-gray-200 bg-gray-50/50 flex flex-col justify-between gap-4"
              >
                <div className="space-y-2">
                  <div className="flex items-center justify-between gap-2 flex-wrap">
                    <Badge status="processing">{item.platform}</Badge>
                    <Badge status={ENROLLMENT_BADGE[item.status] || 'uploaded'}>
                      {item.status.replace('_', ' ')}
                    </Badge>
                  </div>
                  <h3 className="text-base font-semibold text-gray-900">{item.title}</h3>
                  {(item.instructor || item.category) && (
                    <p className="text-xs text-gray-500">
                      {[item.category, item.instructor].filter(Boolean).join(' · ')}
                    </p>
                  )}
                  {item.notes && (
                    <p className="text-xs text-gray-600 bg-white p-2 rounded border border-gray-200">
                      {item.notes}
                    </p>
                  )}
                </div>

                <div className="space-y-3">
                  <div>
                    <div className="flex items-center justify-between text-xs text-gray-600 mb-1">
                      <span>Progress</span>
                      <span className="font-semibold text-indigo-700">{item.progress_percent}%</span>
                    </div>
                    <div className="w-full bg-gray-200 rounded-full h-2 mb-2">
                      <div
                        className="bg-indigo-600 h-2 rounded-full transition-all"
                        style={{ width: `${item.progress_percent}%` }}
                      />
                    </div>
                    <div className="flex items-center gap-1.5 flex-wrap">
                      {[0, 25, 50, 75, 100].map((pct) => (
                        <button
                          key={pct}
                          type="button"
                          onClick={() => handleProgressUpdate(item.id, pct)}
                          className={`px-2 py-0.5 rounded text-xs font-medium border transition-colors ${
                            item.progress_percent === pct
                              ? 'bg-indigo-600 text-white border-indigo-600'
                              : 'bg-white text-gray-600 border-gray-200 hover:bg-gray-100'
                          }`}
                        >
                          {pct}%
                        </button>
                      ))}
                    </div>
                  </div>

                  <div className="flex items-center justify-between gap-2 pt-2 border-t border-gray-200">
                    <a
                      href={item.course_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center text-sm font-medium text-indigo-600 hover:text-indigo-700"
                    >
                      Open Course &rarr;
                    </a>
                    <Button variant="danger" size="sm" onClick={() => setDeleteTarget(item)}>
                      Unenroll
                    </Button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>

      {/* Online Course Catalog */}
      <Card title="Explore Online Platform Courses">
        <div className="space-y-4">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
            <div className="flex flex-wrap gap-1.5">
              {PLATFORMS.map((plat) => (
                <button
                  key={plat}
                  type="button"
                  onClick={() => setPlatformFilter(plat)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${
                    platformFilter === plat
                      ? 'bg-indigo-600 text-white'
                      : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                  }`}
                >
                  {plat}
                </button>
              ))}
            </div>
            <div className="w-full md:w-64">
              <Input
                id="course-search"
                placeholder="Search courses or topics..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
              />
            </div>
          </div>

          {filteredCatalog.length === 0 ? (
            <p className="text-sm text-gray-500 py-6 text-center">
              No matching courses found. Use &ldquo;+ Enroll Custom Course&rdquo; to add any course URL!
            </p>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {filteredCatalog.map((course) => (
                <div
                  key={course.id}
                  className="p-4 rounded-xl border border-gray-200 bg-white flex flex-col justify-between gap-4 hover:shadow-sm transition-shadow"
                >
                  <div className="space-y-2">
                    <div className="flex items-center justify-between gap-2 flex-wrap">
                      <Badge status="processing">{course.platform}</Badge>
                      <Badge status="uploaded">{course.level}</Badge>
                    </div>
                    <h3 className="text-base font-semibold text-gray-900">{course.title}</h3>
                    <p className="text-xs text-indigo-600 font-medium">{course.category}</p>
                    {course.instructor && (
                      <p className="text-xs text-gray-500">By {course.instructor}</p>
                    )}
                    {course.description && (
                      <p className="text-xs text-gray-600 line-clamp-3">{course.description}</p>
                    )}
                  </div>

                  <div className="flex items-center justify-between gap-2 pt-3 border-t border-gray-100">
                    <a
                      href={course.course_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-xs font-medium text-gray-600 hover:text-indigo-600"
                    >
                      Preview &rarr;
                    </a>
                    {course.is_enrolled ? (
                      <Badge status="completed">Enrolled ✓</Badge>
                    ) : (
                      <Button
                        size="sm"
                        loading={enrollingId === course.id}
                        onClick={() => handleCatalogEnroll(course)}
                      >
                        Enroll Now
                      </Button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </Card>

      {/* Custom Course Enroll Modal */}
      <Modal
        isOpen={showCustomModal}
        onClose={() => setShowCustomModal(false)}
        title="Enroll in Any Online Course"
        maxWidth="max-w-lg"
      >
        <form onSubmit={handleCustomEnroll} className="space-y-4">
          <Input
            id="custom-title"
            label="Course Title"
            placeholder="e.g., Full Stack React & Django"
            value={customForm.title}
            onChange={(e) => setCustomForm((p) => ({ ...p, title: e.target.value }))}
            required
          />

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label htmlFor="platform-select" className="block text-sm font-medium text-gray-700 mb-1">
                Online Platform
              </label>
              <select
                id="platform-select"
                value={customForm.platformSelect}
                onChange={(e) => setCustomForm((p) => ({ ...p, platformSelect: e.target.value }))}
                className="block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
              >
                {CUSTOM_PLATFORM_OPTIONS.map((p) => (
                  <option key={p} value={p}>
                    {p}
                  </option>
                ))}
              </select>
            </div>

            <Input
              id="custom-category"
              label="Topic / Category"
              placeholder="e.g., Web Development"
              value={customForm.category}
              onChange={(e) => setCustomForm((p) => ({ ...p, category: e.target.value }))}
            />
          </div>

          {customForm.platformSelect === 'Other' && (
            <Input
              id="custom-platform-name"
              label="Platform Name"
              placeholder="e.g., LinkedIn Learning, Pluralsight, Swayam"
              value={customForm.customPlatform}
              onChange={(e) => setCustomForm((p) => ({ ...p, customPlatform: e.target.value }))}
              required
            />
          )}

          <Input
            id="custom-url"
            label="Course URL"
            type="url"
            placeholder="https://www.coursera.org/learn/..."
            value={customForm.course_url}
            onChange={(e) => setCustomForm((p) => ({ ...p, course_url: e.target.value }))}
            required
          />

          <Input
            id="custom-instructor"
            label="Instructor / University (optional)"
            placeholder="e.g., Stanford University"
            value={customForm.instructor}
            onChange={(e) => setCustomForm((p) => ({ ...p, instructor: e.target.value }))}
          />

          <div>
            <label htmlFor="custom-notes" className="block text-sm font-medium text-gray-700 mb-1">
              Study Goal / Notes (optional)
            </label>
            <textarea
              id="custom-notes"
              rows={2}
              placeholder="e.g., Complete Module 1–3 before Friday"
              value={customForm.notes}
              onChange={(e) => setCustomForm((p) => ({ ...p, notes: e.target.value }))}
              className="block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>

          <div className="flex justify-end gap-3 pt-2">
            <Button variant="secondary" onClick={() => setShowCustomModal(false)} disabled={customSaving}>
              Cancel
            </Button>
            <Button type="submit" loading={customSaving}>
              Enroll Course
            </Button>
          </div>
        </form>
      </Modal>

      {/* Unenroll confirmation modal */}
      <Modal
        isOpen={!!deleteTarget}
        onClose={() => setDeleteTarget(null)}
        title="Unenroll from Course"
      >
        <p className="text-sm text-gray-600 mb-6">
          Remove <span className="font-semibold text-gray-900">{deleteTarget?.title}</span> from your enrolled
          courses?
        </p>
        <div className="flex justify-end gap-3">
          <Button variant="secondary" onClick={() => setDeleteTarget(null)} disabled={deleting}>
            Cancel
          </Button>
          <Button variant="danger" onClick={handleUnenroll} loading={deleting}>
            Unenroll
          </Button>
        </div>
      </Modal>
    </div>
  );
}
