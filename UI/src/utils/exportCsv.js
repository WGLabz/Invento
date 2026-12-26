/**
 * Export an array of objects to a CSV file download in the browser.
 * @param {string} filename
 * @param {Array<Record<string, unknown>>} rows
 * @param {Array<{ key: string, label: string }>} columns
 */
export function exportToCsv(filename, rows, columns) {
  if (!rows?.length) return
  const escape = (val) => {
    let str = val == null ? '' : String(val)
    // Neutralize spreadsheet formula injection (CWE-1236)
    if (/^[=+\-@\t\r]/.test(str)) {
      str = `'${str}`
    }
    return /[",\n\r]/.test(str) ? `"${str.replace(/"/g, '""')}"` : str
  }
  const header = columns.map((c) => escape(c.label)).join(',')
  const body = rows.map((row) => columns.map((c) => escape(row[c.key])).join(',')).join('\n')
  const blob = new Blob([`${header}\n${body}`], { type: 'text/csv;charset=utf-8;' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  link.click()
  URL.revokeObjectURL(url)
}
