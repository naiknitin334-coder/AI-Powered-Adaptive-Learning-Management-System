import { useState } from 'react';
import Button from '../common/Button';
import Badge from '../common/Badge';

function renderFormattedLine(text, keyPrefix) {
  // Safely render **bold** and `code` spans without raw HTML injection
  const parts = text.split(/(\*\*[^*]+\*\*|`[^`]+`)/g);
  return parts.map((part, idx) => {
    if (part.startsWith('**') && part.endsWith('**')) {
      return (
        <strong key={`${keyPrefix}-${idx}`} className="font-semibold text-gray-900">
          {part.slice(2, -2)}
        </strong>
      );
    }
    if (part.startsWith('`') && part.endsWith('`')) {
      return (
        <code
          key={`${keyPrefix}-${idx}`}
          className="px-1.5 py-0.5 rounded bg-gray-100 text-indigo-700 font-mono text-xs"
        >
          {part.slice(1, -1)}
        </code>
      );
    }
    return <span key={`${keyPrefix}-${idx}`}>{part}</span>;
  });
}

function RichLessonContent({ content }) {
  const blocks = (content || '').split(/\n\n+/);
  return (
    <div className="space-y-4 text-gray-700 text-sm sm:text-base leading-relaxed">
      {blocks.map((block, bIdx) => {
        const trimmed = block.trim();
        if (!trimmed) return null;

        if (trimmed.startsWith('### ')) {
          const lines = trimmed.split('\n');
          const heading = lines[0].replace(/^###\s+/, '');
          const rest = lines.slice(1).join('\n').trim();
          return (
            <div key={bIdx} className="space-y-2 pt-2">
              <h3 className="text-lg font-bold text-gray-900">{heading}</h3>
              {rest && <RichLessonContent content={rest} />}
            </div>
          );
        }

        const lines = trimmed.split('\n');
        const isBulletList = lines.every((l) => l.trim().startsWith('- '));
        if (isBulletList) {
          return (
            <ul key={bIdx} className="list-disc pl-5 space-y-1.5">
              {lines.map((line, lIdx) => (
                <li key={lIdx}>{renderFormattedLine(line.trim().slice(2), `${bIdx}-${lIdx}`)}</li>
              ))}
            </ul>
          );
        }

        const isNumberedList = lines.every((l) => /^\d+\.\s+/.test(l.trim()));
        if (isNumberedList) {
          return (
            <ol key={bIdx} className="list-decimal pl-5 space-y-1.5">
              {lines.map((line, lIdx) => (
                <li key={lIdx}>
                  {renderFormattedLine(line.trim().replace(/^\d+\.\s+/, ''), `${bIdx}-${lIdx}`)}
                </li>
              ))}
            </ol>
          );
        }

        return <p key={bIdx}>{renderFormattedLine(trimmed, `${bIdx}`)}</p>;
      })}
    </div>
  );
}

export default function LessonPlayer({
  lesson,
  completing = false,
  bookmarking = false,
  generatingQuiz = false,
  onToggleComplete,
  onToggleBookmark,
  onNavigateLesson,
  onGenerateQuiz,
}) {
  const [quizCount, setQuizCount] = useState(5);
  const [quizDifficulty, setQuizDifficulty] = useState('mixed');

  if (!lesson) return null;

  return (
    <div className="bg-white rounded-2xl border border-gray-200 shadow-2xs overflow-hidden">
      {/* Header */}
      <div className="p-5 sm:p-6 border-b border-gray-100 space-y-3">
        <div className="flex items-center justify-between gap-3 flex-wrap">
          <p className="text-xs font-medium text-indigo-600">
            {lesson.course_title} &rsaquo; {lesson.module_title}
          </p>
          <div className="flex items-center gap-2">
            <Badge status={lesson.is_completed ? 'completed' : 'in_progress'}>
              {lesson.is_completed ? 'Completed' : 'In Progress'}
            </Badge>
            <span className="text-xs text-gray-500">{lesson.duration} min</span>
          </div>
        </div>

        <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-4">
          <div>
            <h1 className="text-xl sm:text-2xl font-bold text-gray-900">{lesson.title}</h1>
            {lesson.description && (
              <p className="text-sm text-gray-600 mt-1">{lesson.description}</p>
            )}
          </div>

          <div className="flex items-center gap-2 shrink-0">
            <Button
              variant={lesson.is_bookmarked ? 'primary' : 'outline'}
              size="sm"
              loading={bookmarking}
              onClick={onToggleBookmark}
              title={lesson.is_bookmarked ? 'Remove bookmark' : 'Bookmark lesson'}
            >
              {lesson.is_bookmarked ? '★ Bookmarked' : '☆ Bookmark'}
            </Button>
          </div>
        </div>
      </div>

      {/* Video Player when video_url is available */}
      {lesson.video_url && (
        <div className="bg-black aspect-video w-full">
          <iframe
            src={lesson.video_url}
            title={lesson.title}
            className="w-full h-full"
            allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
            allowFullScreen
          />
        </div>
      )}

      {/* Rich Lesson Content */}
      <div className="p-5 sm:p-8 space-y-6">
        <RichLessonContent content={lesson.content} />

        {/* Downloadable Study Materials */}
        {lesson.downloadable_resources?.length > 0 && (
          <div className="bg-gray-50 border border-gray-200 rounded-xl p-4 space-y-2">
            <h4 className="text-sm font-semibold text-gray-900">Downloadable Study Resources</h4>
            <ul className="space-y-1.5">
              {lesson.downloadable_resources.map((res, idx) => (
                <li key={idx}>
                  <a
                    href={res.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-sm text-indigo-600 hover:underline inline-flex items-center gap-1.5"
                  >
                    <span>&#128196;</span>
                    <span>{res.title || 'Study Resource'}</span>
                    <span>&rarr;</span>
                  </a>
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* Lesson Quiz Generator */}
        <div className="bg-indigo-50/60 border border-indigo-100 rounded-xl p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h4 className="text-sm font-bold text-indigo-950">Practice Quiz from This Lesson</h4>
            <p className="text-xs text-indigo-700 mt-0.5">
              Test your understanding with AI-generated MCQs saved to your Quiz History.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <select
              aria-label="Question count"
              value={quizCount}
              onChange={(e) => setQuizCount(Number(e.target.value))}
              className="text-xs bg-white border border-indigo-200 rounded-lg px-2.5 py-1.5 focus:outline-none"
            >
              <option value={5}>5 Qs</option>
              <option value={10}>10 Qs</option>
              <option value={15}>15 Qs</option>
            </select>
            <select
              aria-label="Quiz difficulty"
              value={quizDifficulty}
              onChange={(e) => setQuizDifficulty(e.target.value)}
              className="text-xs bg-white border border-indigo-200 rounded-lg px-2.5 py-1.5 focus:outline-none"
            >
              <option value="mixed">Mixed</option>
              <option value="easy">Easy</option>
              <option value="medium">Medium</option>
              <option value="hard">Hard</option>
            </select>
            <Button
              size="sm"
              loading={generatingQuiz}
              onClick={() => onGenerateQuiz(quizCount, quizDifficulty)}
            >
              Generate Quiz
            </Button>
          </div>
        </div>
      </div>

      {/* Footer Controls */}
      <div className="px-5 py-4 bg-gray-50 border-t border-gray-200 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <Button
            variant="secondary"
            size="sm"
            disabled={!lesson.prev_lesson_id}
            onClick={() => onNavigateLesson(lesson.prev_lesson_id)}
          >
            &larr; Previous Lesson
          </Button>
          <Button
            variant="secondary"
            size="sm"
            disabled={!lesson.next_lesson_id}
            onClick={() => onNavigateLesson(lesson.next_lesson_id)}
          >
            Next Lesson &rarr;
          </Button>
        </div>

        <Button
          variant={lesson.is_completed ? 'outline' : 'primary'}
          size="sm"
          loading={completing}
          onClick={() => onToggleComplete(!lesson.is_completed)}
        >
          {lesson.is_completed ? '✓ Completed (Undo)' : 'Mark as Completed'}
        </Button>
      </div>
    </div>
  );
}
