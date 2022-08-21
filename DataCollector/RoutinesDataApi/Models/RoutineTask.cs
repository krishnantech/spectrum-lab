using Microsoft.AspNetCore.Datasync.EFCore;

namespace RoutinesDataApi.Models
{
    public enum Result
    {
        Success,
        Failure
    }

    public class RoutineTask : EntityTableData
    {
        public string? RoutineId { get; set; }
        public string? Name { get; set; }
        public Result TaskResult { get; set; }
        public DateTime TaskTime { get; set; }
    }
}
