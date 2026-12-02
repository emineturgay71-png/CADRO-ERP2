import { lazy } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router'
import { FrappeProvider } from 'frappe-react-sdk'
import { Toaster } from '@/components/ui/sonner'
import BankReconciliation from '@/pages/BankReconciliation'
import BankStatementImporterContainer from '@/pages/BankStatementImporterContainer'
import { TooltipProvider } from './components/ui/tooltip'
import { LucideProvider } from 'lucide-react'
import { ThemeProvider } from './components/ui/theme-provider'

const BankStatementImporter = lazy(() => import('@/pages/BankStatementImporter'))
const ViewBankStatementImportLog = lazy(() => import('@/pages/ViewBankStatementImportLog'))

// Accounting workspace: core financial pages (Faz 6)
const ChartOfAccounts = lazy(() => import('@/pages/Accounting/ChartOfAccounts'))
const GLPostingProfiles = lazy(() => import('@/pages/Accounting/PostingProfiles'))
const GeneralLedger = lazy(() => import('@/pages/Accounting/GeneralLedger'))
const TrialBalance = lazy(() => import('@/pages/Accounting/TrialBalance'))
const FinancialStatements = lazy(() => import('@/pages/Accounting/FinancialStatements'))
const TurkishReports = lazy(() => import('@/pages/Accounting/TurkishReports'))
const EDocumentManager = lazy(() => import('@/pages/Accounting/EDocumentManager'))

function App() {

	return (
		<LucideProvider strokeWidth={1.5}>
			<TooltipProvider>
				<FrappeProvider
					swrConfig={{ errorRetryCount: 2 }}
					socketPort={import.meta.env.VITE_SOCKET_PORT || window.location.port}
					siteName={window.frappe?.boot?.sitename ?? import.meta.env.VITE_SITE_NAME}>
					<ThemeProvider defaultTheme={window.frappe?.boot?.desk_theme ?? 'Automatic'}>
						{window.frappe?.boot?.user?.name && window.frappe?.boot?.user?.name !== 'Guest' &&
							<BrowserRouter>
								<Routes>
									{/* Banking: reconciliation, statement import */}
									<Route path="/banking" element={<BankReconciliation />} />
									<Route path="/banking/statement-importer" element={<BankStatementImporterContainer />}>
										<Route index element={<BankStatementImporter />} />
										<Route path=":id" element={<ViewBankStatementImportLog />} />
									</Route>

									{/* Accounting: GL, chart of accounts, posting profiles, reports */}
									<Route path="/banking/accounting">
										<Route path="chart-of-accounts" element={<ChartOfAccounts />} />
										<Route path="posting-profiles" element={<GLPostingProfiles />} />
										<Route path="general-ledger" element={<GeneralLedger />} />
										<Route path="trial-balance" element={<TrialBalance />} />
										<Route path="financial-statements" element={<FinancialStatements />} />
										<Route path="tr-reports" element={<TurkishReports />} />
										<Route path="e-documents" element={<EDocumentManager />} />
									</Route>

									<Route path="/" element={<Navigate to="/banking" />} />
									<Route path="*" element={<Navigate to="/banking" />} />
								</Routes>
							</BrowserRouter>
						}
						<Toaster richColors />
					</ThemeProvider>
				</FrappeProvider>
			</TooltipProvider>
		</LucideProvider>
	)
}

export default App
