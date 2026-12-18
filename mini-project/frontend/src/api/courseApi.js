import client from './client';

export const courseApi = {
  // Catalog & Discovery
  getCourses: (params = {}) => client.get('/courses/', { params }),
  getCourseDetails: (courseId) => client.get(`/courses/${courseId}/`),
  getCourseCurriculum: (courseId) => client.get(`/courses/${courseId}/curriculum/`),
  enrollCourse: (courseId) => client.post(`/courses/${courseId}/enroll/`),
  toggleCourseBookmark: (courseId) => client.post(`/courses/${courseId}/bookmark/`),
  getCourseBookmarks: () => client.get('/courses/bookmarks/'),
  generateAICourse: (payload) => client.post('/courses/generate/', payload),

  // My Courses & Progress
  getMyCourses: (params = {}) => client.get('/my-courses/', { params }),
  getCourseProgress: (courseId) => client.get(`/courses/${courseId}/progress/`),
  getMyLearningProgress: () => client.get('/my-learning-progress/'),

  // Lessons, Completion & Bookmarks
  getLesson: (lessonId) => client.get(`/lessons/${lessonId}/`),
  completeLesson: (lessonId, completed = true) =>
    client.post(`/lessons/${lessonId}/complete/`, { completed }),
  toggleBookmark: (lessonId) => client.post(`/lessons/${lessonId}/bookmark/`),
  getMyBookmarks: () => client.get('/my-bookmarks/'),

  // AI Learning Assistant & Quiz Generation
  askLessonAssistant: (lessonId, payload) =>
    client.post(`/lessons/${lessonId}/assistant/`, payload),
  generateLessonQuiz: (lessonId, payload) =>
    client.post(`/lessons/${lessonId}/generate-quiz/`, payload),
  generateModuleQuiz: (moduleId, payload) =>
    client.post(`/modules/${moduleId}/generate-quiz/`, payload),
  generateCourseQuiz: (courseId, payload) =>
    client.post(`/courses/${courseId}/generate-quiz/`, payload),

  // External online platform course tracking
  getExternalCatalog: (params = {}) => client.get('/courses/external/catalog/', { params }),
  getExternalEnrollments: () => client.get('/courses/external/'),
  createExternalEnrollment: (payload) => client.post('/courses/external/', payload),
  updateExternalEnrollment: (id, payload) => client.patch(`/courses/external/${id}/`, payload),
  deleteExternalEnrollment: (id) => client.delete(`/courses/external/${id}/`),
};

export default courseApi;
