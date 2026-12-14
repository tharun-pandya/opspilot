import { useEffect, useRef, useState } from "react";
import { uploadDocument } from "../api/client";
import EmptyState from "../components/EmptyState";
import ErrorAlert from "../components/ErrorAlert";
import FieldsTable from "../components/FieldsTable";
import Loading from "../components/Loading";
import StatusBadge from "../components/StatusBadge";
import { useConfig } from "../context/ConfigContext";

export default function UploadPage() {
  const { config } = useConfig();
  const threshold = config ? config.review_threshold : 70;
  const [files, setFiles] = useState([]);
  const [previews, setPreviews] = useState([]);
  const [results, setResults] = useState([]);
  const [progress, setProgress] = useState("");
  const [error, setError] = useState(null);
  const [dragging, setDragging] = useState(false);
  const previewUrls = useRef([]);

  useEffect(() => () => {
    previewUrls.current.forEach((url) => URL.revokeObjectURL(url));
    previewUrls.current = [];
  }, []);

  const chooseFiles = (chosen) => {
    previewUrls.current.forEach((url) => URL.revokeObjectURL(url));
    previewUrls.current = Array.from(chosen).map((file) => URL.createObjectURL(file));
    setFiles(Array.from(chosen));
    setPreviews(previewUrls.current);
  };

  const uploadAll = async () => {
    setError(null);
    for (let index = 0; index < files.length; index += 1) {
      setProgress(`${index + 1} of ${files.length}`);
      try {
        const response = await uploadDocument(files[index]);
        setResults((old) => [...old, { file: files[index].name, ...response }]);
      } catch (failure) {
        setResults((old) => [...old, {
          file: files[index].name,
          status: "error",
          reasons: [failure.message],
          fields: {},
        }]);
      }
    }
    setProgress("");
  };

  return (
    <div>
      <header className="page-header mb-4">
        <h1 className="h3 mb-1">Upload work orders</h1>
        <p className="page-subtitle mb-0">
          Add scanned order images, then check the extracted fields and their confidence.
        </p>
      </header>
      <div className="panel">
        <div className="section-title mb-2">Choose images</div>
        <div
          className={`drop-zone ${dragging ? "drag-over" : ""}`}
          onDragOver={(event) => { event.preventDefault(); setDragging(true); }}
          onDragLeave={() => setDragging(false)}
          onDrop={(event) => {
            event.preventDefault();
            setDragging(false);
            chooseFiles(event.dataTransfer.files);
          }}
        >
          <label htmlFor="file-input" className="form-label">Choose one or more images</label>
          <input id="file-input" type="file" accept="image/*" multiple
            className="form-control" onChange={(event) => chooseFiles(event.target.files)} />
        </div>
      </div>
      {previews.length > 0 && (
        <div className="d-flex flex-wrap gap-3 my-3">
          {previews.map((url, index) => (
            <img key={url} src={url} alt={`Selected document ${index + 1}`} width="90" />
          ))}
        </div>
      )}
      <button type="button" className="btn btn-primary my-3" disabled={!files.length || !!progress}
        onClick={uploadAll}>
        Upload {files.length} files
      </button>
      {progress && <Loading text={`Uploading ${progress}`} />}
      {error && <ErrorAlert message={error} onRetry={uploadAll} />}
      {!results.length && !progress && <EmptyState message="No documents uploaded yet." />}
      <div className="row g-3">
        {results.map((result, index) => (
          <div className="col-md-6" key={`${result.file}-${index}`}>
            <div className="card h-100 result-card">
              <div className="card-body">
                <div className="d-flex justify-content-between align-items-center">
                  <h2 className="h6">{result.file}</h2>
                  <StatusBadge status={result.status} />
                </div>
                <FieldsTable fields={result.fields} threshold={threshold} />
                {result.status === "needs_review" && (
                  <div className="alert alert-warning" role="alert">
                    {result.reasons.join("; ")}
                  </div>
                )}
                {result.status === "error" && (
                  <ErrorAlert message={result.reasons.join("; ")} />
                )}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
