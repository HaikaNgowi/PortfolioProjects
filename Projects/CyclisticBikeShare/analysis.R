# Cyclistic historical R analysis, portable revision of the original 2021 PDF.
# Rscript analysis.R /path/to/data /path/to/output
# install.packages(c("dplyr", "lubridate", "ggplot2", "readr", "tidyr"))
library(dplyr)
library(lubridate)
library(ggplot2)
library(readr)
library(tidyr)

args <- commandArgs(trailingOnly=TRUE)
if(length(args)<1) stop("Pass the folder containing official monthly CSV or ZIP archives.")
input <- args[1]
output <- if(length(args)>=2) args[2] else "r_outputs"
dir.create(output, recursive=TRUE, showWarnings=FALSE)
months <- format(seq(as.Date("2020-04-01"), as.Date("2021-03-01"), by="month"), "%Y%m")
fields <- c("ride_id", "started_at", "ended_at", "member_casual", "rideable_type", "start_station_name")

load_month <- function(month) {
  stem <- paste0(month,"-divvy-tripdata")
  csv <- file.path(input,paste0(stem,".csv"))
  if(file.exists(csv)) return(read_csv(csv,col_select=all_of(fields),col_types=cols(.default=col_character())))
  archive <- file.path(input,paste0(stem,".zip"))
  members <- unzip(archive,list=TRUE)$Name
  members <- members[grepl("\\.csv$", members) & !grepl("^\\._", basename(members))]
  stopifnot(length(members)==1)
  read_csv(unz(archive,members[1]),col_select=all_of(fields),col_types=cols(.default=col_character()))
}
raw <- bind_rows(lapply(months,load_month))
# Time fields use reported local wall time (UTC parser to avoid DST shifts).
rides <- raw %>%
  mutate(started_at=ymd_hms(started_at,tz="UTC",quiet=TRUE),
         ended_at=ymd_hms(ended_at,tz="UTC",quiet=TRUE),
         Minutes=as.numeric(difftime(ended_at,started_at,units="mins"))) %>%
  filter(!is.na(ride_id),trimws(ride_id)!="",member_casual %in% c("member","casual"),
         started_at>=ymd("2020-04-01",tz="UTC"),started_at<ymd("2021-04-01",tz="UTC"),Minutes>0) %>%
  distinct() %>% group_by(ride_id) %>% filter(n()==1L) %>% ungroup() %>%
  mutate(rideable_type=if_else(is.na(rideable_type)|trimws(rideable_type)=="","Unknown",rideable_type),
         Ymd=as.Date(started_at),Weekly=floor_date(Ymd,"week",week_start=1),start_hour=hour(started_at))
# Missing station belongs only in station-specific checks, not overall exclusion.
bikerides2 <- rides %>% group_by(Weekly,start_hour) %>%
  summarise(Minutes=sum(Minutes),Mean=mean(Minutes),Median=median(Minutes),
            Max=max(Minutes),Min=min(Minutes),Count=n(),.groups="drop")
biketype <- rides %>% group_by(member_casual,rideable_type,Weekly) %>%
  summarise(Minutes=sum(Minutes),Mean=mean(Minutes),Median=median(Minutes),
            Max=max(Minutes),Min=min(Minutes),Count=n(),.groups="drop")
stopifnot(sum(bikerides2$Count)==nrow(rides),sum(biketype$Count)==nrow(rides))
write_csv(bikerides2,file.path(output,"weekly_hourly.csv"))
write_csv(biketype,file.path(output,"weekly_bike_type.csv"))
save_plot <- function(plot,name) ggsave(file.path(output,name),plot,width=11,height=5,dpi=150)
save_plot(ggplot(bikerides2,aes(start_hour,Count))+geom_col(fill="#70233D")+
  labs(title="Rides by starting hour",x="Hour",y="Trips"),"hourly.png")
save_plot(ggplot(biketype,aes(Weekly,Count,fill=rideable_type))+geom_col()+
  labs(title="Weekly rides by bike type"),"weekly_bike_type.png")
save_plot(ggplot(biketype,aes(Weekly,Count,fill=member_casual))+geom_col()+
  labs(title="Weekly rides by rider type"),"weekly_rider_type.png")
save_plot(ggplot(biketype,aes(Weekly,Minutes))+geom_col(fill="#70233D")+facet_wrap(~rideable_type)+
  labs(title="Weekly ride minutes by bike type"),"weekly_minutes_by_bike.png")
save_plot(ggplot(biketype,aes(Weekly,Minutes,fill=rideable_type))+geom_area(position="stack")+
  labs(title="Weekly ride minutes by bike type"),"weekly_minutes_area.png")
# Actual 28-day daily rolling mean, rather than labeling weekly totals a moving average.
daily <- rides %>% count(Ymd,name="Count") %>%
  complete(Ymd=seq(as.Date("2020-04-01"),as.Date("2021-03-31"),by="day"),fill=list(Count=0)) %>%
  arrange(Ymd) %>% mutate(rolling28=as.numeric(stats::filter(Count,rep(1/28,28),sides=1)))
write_csv(daily,file.path(output,"daily_moving_average.csv"))
save_plot(ggplot(daily,aes(Ymd,Count))+geom_line(alpha=.35)+geom_line(aes(y=rolling28),color="#70233D")+
  labs(title="Daily rides: 28-day moving average"),"daily_moving_average.png")
