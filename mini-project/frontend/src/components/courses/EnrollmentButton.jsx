import Button from '../common/Button';

export default function EnrollmentButton({
  isEnrolled,
  loading = false,
  onEnroll,
  onContinue,
  size = 'md',
  className = '',
}) {
  if (isEnrolled) {
    return (
      <Button
        variant="outline"
        size={size}
        onClick={onContinue}
        className={className}
      >
        Continue Learning &rarr;
      </Button>
    );
  }

  return (
    <Button
      size={size}
      loading={loading}
      onClick={onEnroll}
      className={className}
    >
      Enroll Now
    </Button>
  );
}
