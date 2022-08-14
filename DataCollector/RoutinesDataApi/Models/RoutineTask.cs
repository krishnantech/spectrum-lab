namespace RoutinesDataApi.Models
{
    public enum Result
    {
        Success,
        Failure
    }

    public class RoutineTask
    {
        public long Id { get; set; }
        public long RoutineId { get; set; }
        public string? Name { get; set; }
        public Result TaskResult { get; set; }
        public DateTime TaskTime { get; set; }
    }
}
