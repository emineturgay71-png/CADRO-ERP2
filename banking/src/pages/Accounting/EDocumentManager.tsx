import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { AlertCircleIcon, CheckCircleIcon, ClockIcon, FileIcon, FileWarningIcon, Loader2Icon, SendIcon, XCircleIcon } from "lucide-react"

interface EDocumentLog {
  name: string
  e_document_type: string
  direction: string
  status: string
  correlation_id: string
  reference_doctype: string
  reference_name: string
  created_on: string
}

const MOCK_LOGS: EDocumentLog[] = [
  {
    name: "EDOC-00001",
    e_document_type: "e-fatura",
    direction: "outbound",
    status: "accepted",
    correlation_id: "550e8400-e29b-41d4-a716-446655440000",
    reference_doctype: "Sales Invoice",
    reference_name: "ACC-SINV-2026-00001",
    created_on: "2026-11-28 10:30:00",
  },
  {
    name: "EDOC-00002",
    e_document_type: "e-arsiv",
    direction: "outbound",
    status: "queued",
    correlation_id: "550e8400-e29b-41d4-a716-446655440001",
    reference_doctype: "Sales Invoice",
    reference_name: "ACC-SINV-2026-00002",
    created_on: "2026-11-28 11:00:00",
  },
]

const STATUS_CONFIG: Record<string, { label: string; icon: typeof CheckCircleIcon; className: string }> = {
  draft: { label: "Taslak", icon: FileIcon, className: "bg-gray-100 text-gray-700" },
  queued: { label: "Kuyrukta", icon: ClockIcon, className: "bg-blue-100 text-blue-700" },
  processing: { label: "İşleniyor", icon: Loader2Icon, className: "bg-yellow-100 text-yellow-700" },
  accepted: { label: "Kabul Edildi", icon: CheckCircleIcon, className: "bg-green-100 text-green-700" },
  rejected: { label: "Reddedildi", icon: XCircleIcon, className: "bg-red-100 text-red-700" },
  cancelled: { label: "İptal Edildi", icon: AlertCircleIcon, className: "bg-orange-100 text-orange-700" },
  failed: { label: "Başarısız", icon: FileWarningIcon, className: "bg-red-100 text-red-700" },
}

const DOC_TYPE_LABELS: Record<string, string> = {
  "e-fatura": "E-Fatura",
  "e-arsiv": "E-Arşiv",
  "e-irsaliye": "E-İrsaliye",
  "e-defter": "E-Defter",
}

export default function EDocumentManager() {
  return (
    <div className="p-6 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold tracking-tight">E-Belge Yönetimi</h2>
          <p className="text-muted-foreground mt-1">
            GİB e-Fatura, e-Arşiv, e-İrsaliye ve e-Defter belge takibi
          </p>
        </div>
        <button className="inline-flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors">
          <SendIcon className="h-4 w-4" />
          Yeni E-Belge Gönder
        </button>
      </div>

      {/* İstatistik kartları */}
      <div className="grid gap-4 md:grid-cols-4">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">Toplam Belge</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold">12</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">Kabul Edilen</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold text-green-600">8</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">Bekleyen</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold text-blue-600">3</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">Hatalı</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold text-red-600">1</p>
          </CardContent>
        </Card>
      </div>

      {/* Belge listesi */}
      <Card>
        <CardHeader>
          <CardTitle>E-Belge Logları</CardTitle>
          <CardDescription>Gönderilen ve alınan tüm e-belgelerin durum takibi</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b text-left">
                  <th className="py-3 px-2 font-medium text-muted-foreground">Belge No</th>
                  <th className="py-3 px-2 font-medium text-muted-foreground">Belge Türü</th>
                  <th className="py-3 px-2 font-medium text-muted-foreground">Yön</th>
                  <th className="py-3 px-2 font-medium text-muted-foreground">Referans</th>
                  <th className="py-3 px-2 font-medium text-muted-foreground">Durum</th>
                  <th className="py-3 px-2 font-medium text-muted-foreground">Tarih</th>
                </tr>
              </thead>
              <tbody>
                {MOCK_LOGS.map((log) => {
                  const statusCfg = STATUS_CONFIG[log.status] || STATUS_CONFIG.draft
                  const StatusIcon = statusCfg.icon
                  return (
                    <tr key={log.name} className="border-b hover:bg-gray-50">
                      <td className="py-3 px-2 font-mono text-xs">{log.name}</td>
                      <td className="py-3 px-2">{DOC_TYPE_LABELS[log.e_document_type] || log.e_document_type}</td>
                      <td className="py-3 px-2">
                        <Badge variant="outline" className="text-xs">
                          {log.direction === "outbound" ? "Giden" : "Gelen"}
                        </Badge>
                      </td>
                      <td className="py-3 px-2 font-mono text-xs">{log.reference_name}</td>
                      <td className="py-3 px-2">
                        <Badge className={`inline-flex items-center gap-1 text-xs ${statusCfg.className}`}>
                          <StatusIcon className="h-3 w-3" />
                          {statusCfg.label}
                        </Badge>
                      </td>
                      <td className="py-3 px-2 text-muted-foreground text-xs">{log.created_on}</td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>

      {/* GİB Bağlantı Bilgileri */}
      <Card>
        <CardHeader>
          <CardTitle>GİB Entegrasyon Durumu</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2">
          <div className="flex items-center gap-2 text-sm">
            <CheckCircleIcon className="h-4 w-4 text-green-600" />
            <span>Adaptör Tipi: <strong>GİB Özel Entegrasyon</strong></span>
          </div>
          <div className="flex items-center gap-2 text-sm">
            <CheckCircleIcon className="h-4 w-4 text-green-600" />
            <span>Ortam: <strong>Test</strong></span>
          </div>
          <div className="flex items-center gap-2 text-sm">
            <AlertCircleIcon className="h-4 w-4 text-amber-600" />
            <span className="text-muted-foreground">Mali Mühür yapılandırması bekleniyor</span>
          </div>
          <div className="mt-3 p-3 bg-amber-50 rounded-lg border border-amber-200 text-sm text-amber-800">
            ⚠️ Bu adaptör GİB teknik mimarisine uygun olarak geliştirilmiştir. Üretim kullanımı
            öncesinde Mali Mühür/XAdES imzalama ve GİB uç noktalarına bağlantı için sertifikalı
            bir mali danışman onayı zorunludur.
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
