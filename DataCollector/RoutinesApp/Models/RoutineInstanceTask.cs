using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;

namespace RoutinesApp.Models
{
    public enum Result
    {
        NotExecuted,
        Success,
        Failure
    }

    internal class RoutineInstanceTask
    {
        public string Id { get; set; }
        public string RoutineId { get; set; }
        public string RoutineInstanceId { get; set; }
        public string? Name { get; set; }
        public Result TaskResult { get; set; }
        public DateTime TaskTime { get; set; }
        public bool Success { get { return TaskResult == Result.Success || TaskResult == Result.NotExecuted; }  }
        public bool Failure { get { return TaskResult == Result.Failure || TaskResult == Result.NotExecuted; } }
        public double SuccessOpacity { get { return (Success == true) ? 1.0 : 0.5; } }
        public double FailureOpacity { get { return (Failure == true) ? 1.0 : 0.5; } }
        public double SuccessButtonDimension { get { return (Success == true) ? 40 : 20; } }
        public double FailureButtonDimension { get { return (Failure == true) ? 40 : 20; } }
    }
}
