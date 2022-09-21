using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;

namespace RoutinesApp.Models
{
    public enum Result
    {
        Success,
        Failure
    }

    internal class RoutineTask
    {
        public string Id { get; set; }
        public string RoutineId { get; set; }
        public string? Name { get; set; }
        public Result TaskResult { get; set; }
        public DateTime TaskTime { get; set; }
    }
}
