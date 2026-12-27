import { CheckCircle, XCircle, Wrench } from "lucide-react";

export default function ToolTrace({ trace, latency }) {
  return (
    <details className="tool-trace">
      <summary>
        <Wrench size={15} />
        MCP Tool Execution ({trace.length})
      </summary>

      {trace.map((item, i) => (
        <div className="trace-item" key={i}>
          {item.status === "success" ? (
            <CheckCircle size={16} color="#16a34a" />
          ) : (
            <XCircle size={16} color="#dc2626" />
          )}

          <div>
            <strong>{item.tool}</strong>

            <span className="trace-status">
              {item.status}
            </span>

            {item.arguments && (
              <pre>
                {JSON.stringify(item.arguments, null, 2)}
              </pre>
            )}
          </div>
        </div>
      ))}

      {latency != null && (
        <p className="latency">
          Response time: {(latency / 1000).toFixed(2)} seconds
        </p>
      )}
    </details>
  );
}