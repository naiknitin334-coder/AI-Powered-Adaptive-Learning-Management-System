import { useState } from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import Button from '../common/Button';
import GenerateCourseModal from './GenerateCourseModal';

const COURSE_TABS = [
  { label: 'Explore Courses', to: '/courses', end: true },
  { label: 'My Courses', to: '/courses/my-courses' },
  { label: 'Learning Progress', to: '/courses/progress' },
  { label: 'Bookmarks', to: '/courses/bookmarks' },
];

export default function CoursesSubNav({ onOpenGenerateModal, onCourseGenerated }) {
  const [internalModalOpen, setInternalModalOpen] = useState(false);
  const navigate = useNavigate();

  const handleOpen = () => {
    if (onOpenGenerateModal) {
      onOpenGenerateModal();
    } else {
      setInternalModalOpen(true);
    }
  };

  const handleGenerated = (course) => {
    if (onCourseGenerated) {
      onCourseGenerated(course);
    } else if (course?.is_enrolled) {
      navigate(`/courses/${course.id}/learn`);
    } else {
      navigate('/courses');
    }
  };

  return (
    <>
      <div className="bg-white rounded-2xl border border-slate-200/80 px-4 py-2.5 shadow-xs flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-1.5 sm:gap-2">
          {COURSE_TABS.map((tab) => (
            <NavLink
              key={tab.to}
              to={tab.to}
              end={tab.end}
              className={({ isActive }) =>
                `px-3.5 py-2 rounded-xl text-sm font-medium transition-colors ${
                  isActive
                    ? 'bg-indigo-600 text-white shadow-xs'
                    : 'text-slate-600 hover:text-indigo-700 hover:bg-indigo-50'
                }`
              }
            >
              {tab.label}
            </NavLink>
          ))}
        </div>

        <Button
          size="sm"
          onClick={handleOpen}
          className="rounded-xl px-4 py-2 font-semibold shrink-0"
        >
          + Generate AI Course
        </Button>
      </div>

      {!onOpenGenerateModal && (
        <GenerateCourseModal
          isOpen={internalModalOpen}
          onClose={() => setInternalModalOpen(false)}
          onCourseGenerated={handleGenerated}
        />
      )}
    </>
  );
}
