import { fetchTraceDetail } from "../../../lib/api";
import { TraceViewer } from "../../../components/TraceViewer";

export default async function TracePage({ params }: { params: { traceId: string } }) {
  const detail = await fetchTraceDetail(params.traceId);
  return <TraceViewer detail={detail} />;
}

