import { Routes, Route, Navigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import AppLayout from '../components/layout/AppLayout';
import LoadingSpinner from '../components/common/LoadingSpinner';

import LoginPage from '../pages/LoginPage';
import RegisterPage from '../pages/RegisterPage';
import DashboardPage from '../pages/DashboardPage';
import MaterialsPage from '../pages/MaterialsPage';
import MaterialDetailPage from '../pages/MaterialDetailPage';
import CoursesPage from '../pages/CoursesPage';
import CourseList from '../pages/courses/CourseList';
import CourseDetails from '../pages/courses/CourseDetails';
import MyCourses from '../pages/courses/MyCourses';
import CoursePlayer from '../pages/courses/CoursePlayer';
import LearningProgress from '../pages/courses/LearningProgress';
import MyBookmarks from '../pages/courses/MyBookmarks';
import QuizListPage from '../pages/QuizListPage';
import QuizAttemptPage from '../pages/QuizAttemptPage';
import QuizResultPage from '../pages/QuizResultPage';
import AnalyticsPage from '../pages/AnalyticsPage';
import StudyPlanPage from '../pages/StudyPlanPage';
import StudyPlanTopicPage from '../pages/StudyPlanTopicPage';
import ProfilePage from '../pages/ProfilePage';
import NotFoundPage from '../pages/NotFoundPage';

function ProtectedRoute({ children }) {
  const { isAuthenticated, loading } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <LoadingSpinner size="lg" />
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  return children;
}

function PublicOnlyRoute({ children }) {
  const { isAuthenticated, loading } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <LoadingSpinner size="lg" />
      </div>
    );
  }

  if (isAuthenticated) {
    return <Navigate to="/dashboard" replace />;
  }

  return children;
}

export default function AppRoutes() {
  return (
    <Routes>
      <Route
        path="/login"
        element={
          <PublicOnlyRoute>
            <LoginPage />
          </PublicOnlyRoute>
        }
      />
      <Route
        path="/register"
        element={
          <PublicOnlyRoute>
            <RegisterPage />
          </PublicOnlyRoute>
        }
      />

      <Route
        element={
          <ProtectedRoute>
            <AppLayout />
          </ProtectedRoute>
        }
      >
        <Route path="/dashboard" element={<DashboardPage />} />
        <Route path="/materials" element={<MaterialsPage />} />
        <Route path="/materials/:id" element={<MaterialDetailPage />} />
        <Route path="/courses" element={<CourseList />} />
        <Route path="/courses/my-courses" element={<MyCourses />} />
        <Route path="/courses/progress" element={<LearningProgress />} />
        <Route path="/courses/bookmarks" element={<MyBookmarks />} />
        <Route path="/courses/external" element={<CoursesPage />} />
        <Route path="/courses/:id" element={<CourseDetails />} />
        <Route path="/courses/:id/learn" element={<CoursePlayer />} />
        <Route path="/quizzes" element={<QuizListPage />} />
        <Route path="/quizzes/:id" element={<QuizAttemptPage />} />
        <Route path="/quizzes/:id/attempt" element={<QuizAttemptPage />} />
        <Route path="/attempts/:attemptId/result" element={<QuizResultPage />} />
        <Route path="/quizzes/:id/result" element={<QuizResultPage />} />
        <Route path="/analytics" element={<AnalyticsPage />} />
        <Route path="/study-plan" element={<StudyPlanPage />} />
        <Route path="/study-plan/topic" element={<StudyPlanTopicPage />} />
        <Route path="/profile" element={<ProfilePage />} />
      </Route>

      <Route path="/" element={<Navigate to="/dashboard" replace />} />
      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  );
}
