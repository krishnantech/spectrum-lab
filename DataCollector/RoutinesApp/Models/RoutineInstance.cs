using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;

namespace RoutinesApp.Models
{
    internal class RoutineInstance
    {
        public string Id { get; set; }
        public string RoutineId { get; set; }
        public DateTime TaskTime { get; set; }
        public DateTime LastModified { get; set; }
    }
}
