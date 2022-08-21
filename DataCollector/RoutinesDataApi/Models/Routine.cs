using Microsoft.AspNetCore.Datasync.EFCore;

namespace RoutinesDataApi.Models
{
    public class Routine : EntityTableData
    {
        public string? Name { get; set; }
    }
}
