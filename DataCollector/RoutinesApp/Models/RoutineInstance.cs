using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;

namespace RoutinesApp.Models
{
    internal class RoutineInstance
    {
        public RoutineInstance(string id, string routineId, DateTime taskTime, DateTime lastModified)
        {
            this.Id = id;
            this.RoutineId = routineId;
            this.TaskTime = taskTime;
            this.LastModified = lastModified;   
        }

        public string Id { get; set; }
        public string RoutineId { get; set; }
        public DateTime TaskTime { get; set; }
        public DateTime LastModified { get; set; }
    }
}
