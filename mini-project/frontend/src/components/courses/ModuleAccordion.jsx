import { useState } from 'react';
import LessonItem from './LessonItem';
import Button from '../common/Button';

export default function ModuleAccordion({
  module,
  defaultOpen = false,
  isEnrolled = false,
  activeLessonId = null,
  togglingLessonId = null,
  onSelectLesson,
  onToggleLessonCheck,
  onGenerateModuleQuiz,
  generatingQuizModuleId = null,
}) {
  const [isOpen, setIsOpen] = useState(defaultOpen);
  const completedCount = (module.lessons || []).filter((l) => l.is_completed).length;
  const totalCount = (module.lessons || []).length;

  return (
    <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
      <button
        type="button"
        onClick={() => setIsOpen((prev) => !prev)}
        className="w-full px-5 py-4 flex items-center justify-between gap-4 text-left hover:bg-gray-50 transition-colors"
      >
        <div className="min-w-0">
          <div className="flex items-center gap-2">
            <span className="text-xs font-semibold uppercase tracking-wider text-indigo-600">
              Module {module.order}
            </span>
            <span className="text-xs text-gray-400">
              · {totalCount} {totalCount === 1 ? 'lesson' : 'lessons'}
              {isEnrolled && ` · ${completedCount}/${totalCount} completed`}
            </span>
          </div>
          <h3 className="text-base font-semibold text-gray-900 mt-0.5">{module.title}</h3>
          {module.description && (
            <p className="text-xs text-gray-500 mt-0.5">{module.description}</p>
          )}
        </div>
        <svg
          className={`w-5 h-5 text-gray-400 shrink-0 transition-transform duration-200 ${
            isOpen ? 'rotate-180' : ''
          }`}
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
        </svg>
      </button>

      {isOpen && (
        <div className="px-4 pb-4 pt-1 border-t border-gray-100 space-y-1.5">
          {(module.lessons || []).map((lesson) => (
            <LessonItem
              key={lesson.id}
              lesson={lesson}
              isActive={lesson.id === activeLessonId}
              isEnrolled={isEnrolled}
              togglingLessonId={togglingLessonId}
              onSelect={onSelectLesson}
              onToggleCheck={onToggleLessonCheck}
            />
          ))}

          {isEnrolled && onGenerateModuleQuiz && (
            <div className="pt-2 flex justify-end">
              <Button
                variant="outline"
                size="sm"
                loading={generatingQuizModuleId === module.id}
                onClick={() => onGenerateModuleQuiz(module)}
              >
                Generate Module Quiz
              </Button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
