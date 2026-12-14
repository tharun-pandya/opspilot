export default function EmptyState({ message = "Nothing to show yet." }) {
  return <p className="text-muted">{message}</p>;
}
