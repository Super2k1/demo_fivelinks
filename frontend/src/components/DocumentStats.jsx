const DocumentStats = ({ icon, label, value, color }) => {
  return (
    <div className={`${color} card`}>
      <div className="flex items-center justify-between">
        <div>
          <p className="text-gray-600 text-sm font-medium mb-1">{label}</p>
          <p className="text-3xl font-bold text-gray-900">{value}</p>
        </div>
        <div className="w-12 h-12 flex items-center justify-center opacity-80">{icon}</div>
      </div>
    </div>
  )
}

export default DocumentStats
