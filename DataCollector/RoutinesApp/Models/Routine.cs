using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;

namespace RoutinesApp.Models
{
    internal class Routine
    {
        public string Id { get; set; }
        public string? Name { get; set; }
        public List<string> Tasks { get; set; }
        public DateTime LastModified { get; set; }
    }
}
