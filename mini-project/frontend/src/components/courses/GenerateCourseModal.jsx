import { useState } from 'react';
import courseApi from '../../api/courseApi';
import Modal from '../common/Modal';
import Input from '../common/Input';
import Button from '../common/Button';
import Alert from '../common/Alert';

const CATEGORIES = [
  'Programming',
  'Artificial Intelligence',
  'Data Science',
  'Web Development',
  'Database Management',
];

const DIFFICULTIES = [
  { value: 'beginner', label: 'Beginner' },
  { value: 'intermediate', label: 'Intermediate' },
  { value: 'advanced', label: 'Advanced' },
];

export default function GenerateCourseModal({ isOpen, onClose, onCourseGenerated }) {
  const [topic, setTopic] = useState('');
  const [category, setCategory] = useState('Programming');
  const [difficulty, setDifficulty] = useState('beginner');
  const [enrollImmediately, setEnrollImmediately] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    if (topic.trim().length < 3) {
      setError('Please enter a topic or syllabus name (at least 3 characters).');
      return;
    }

    setGenerating(true);
    try {
      const res = await courseApi.generateAICourse({
        topic: topic.trim(),
        category,
        difficulty,
        enroll_immediately: enrollImmediately,
      });
      setTopic('');
      onCourseGenerated?.(res.data);
      onClose?.();
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.topic?.[0] ||
          'Failed to generate AI course. Please try again.'
      );
    } finally {
      setGenerating(false);
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={() => !generating && onClose?.()}
      title="Generate AI Course"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        <p className="text-sm text-slate-600">
          Enter any topic or syllabus name and StudyPulse AI will craft a structured multi-module interactive course with lessons and quizzes.
        </p>

        {error && <Alert variant="error" message={error} onClose={() => setError('')} />}

        <Input
          id="ai-course-topic"
          label="Topic or Syllabus Name"
          placeholder="e.g., Operating Systems Deadlocks & Scheduling, or React State Architecture"
          value={topic}
          onChange={(e) => setTopic(e.target.value)}
          disabled={generating}
        />

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label htmlFor="ai-course-category" className="block text-sm font-medium text-slate-700 mb-1">
              Category
            </label>
            <select
              id="ai-course-category"
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              disabled={generating}
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
            >
              {CATEGORIES.map((cat) => (
                <option key={cat} value={cat}>
                  {cat}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="ai-course-difficulty" className="block text-sm font-medium text-slate-700 mb-1">
              Difficulty Level
            </label>
            <select
              id="ai-course-difficulty"
              value={difficulty}
              onChange={(e) => setDifficulty(e.target.value)}
              disabled={generating}
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
            >
              {DIFFICULTIES.map((d) => (
                <option key={d.value} value={d.value}>
                  {d.label}
                </option>
              ))}
            </select>
          </div>
        </div>

        <label className="flex items-center gap-2.5 text-sm text-slate-700 cursor-pointer select-none">
          <input
            type="checkbox"
            checked={enrollImmediately}
            onChange={(e) => setEnrollImmediately(e.target.checked)}
            disabled={generating}
            className="w-4 h-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
          />
          Add immediately to My Courses
        </label>

        <div className="flex justify-end gap-3 pt-2">
          <Button
            type="button"
            variant="secondary"
            onClick={onClose}
            disabled={generating}
          >
            Cancel
          </Button>
          <Button type="submit" loading={generating}>
            {generating ? 'Generating Curriculum...' : '+ Generate AI Course'}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
