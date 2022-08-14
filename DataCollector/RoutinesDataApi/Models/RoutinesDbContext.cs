using Microsoft.EntityFrameworkCore;
using System.Diagnostics.CodeAnalysis;

namespace RoutinesDataApi.Models
{
    public class RoutinesDbContext : DbContext
    {
        public RoutinesDbContext(DbContextOptions<RoutinesDbContext> options)
           : base(options)
        {
        }

        public DbSet<Routine> Routines { get; set; } = null!;
        public DbSet<RoutineTask> RoutineTasks { get; set; } = null!;
    }
}
