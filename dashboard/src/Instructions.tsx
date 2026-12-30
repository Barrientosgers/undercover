import { useApi } from "./api";

export function Instructions() {
  const { data, failed } = useApi<{ text: string }>("/api/instructions");
  if (!data) {
    return <p>{failed ? "Could not load the instructions" : "Loading"}</p>;
  }
  return (
    <>
      <h1>Agent's instructions</h1>
      <p>Read only</p>
      <section className="panel">
        <pre>{data.text}</pre>
      </section>
    </>
  );
}
