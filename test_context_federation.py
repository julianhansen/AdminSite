#!/usr/bin/env python3
"""
Context Federation System Test
Test glucose data analysis and correlation with home automation

This test simulates the Context Federation System by:
1. Creating sample glucose monitoring data
2. Creating home automation event data  
3. Analyzing correlations between glucose levels and home automation patterns
4. Demonstrating cross-context data federation
"""

import json
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from core.database import get_db
import random

class ContextFederationTester:
    """Test the Context Federation System with glucose and home automation data"""
    
    def __init__(self):
        self.db = get_db()
        self.test_data = {}
        
    def generate_glucose_data(self, days=7):
        """Generate realistic glucose monitoring data"""
        print("[DATA] Generating glucose monitoring data...")
        
        base_time = datetime.now() - timedelta(days=days)
        glucose_data = []
        
        for day in range(days):
            for hour in range(24):
                # Simulate glucose patterns throughout the day
                timestamp = base_time + timedelta(days=day, hours=hour)
                
                # Base glucose level with circadian rhythm
                if 6 <= hour <= 8:  # Morning spike
                    base_glucose = random.randint(120, 180)
                elif 12 <= hour <= 14:  # Lunch spike  
                    base_glucose = random.randint(140, 200)
                elif 18 <= hour <= 20:  # Dinner spike
                    base_glucose = random.randint(130, 190)
                elif 2 <= hour <= 5:  # Dawn phenomenon
                    base_glucose = random.randint(110, 140)
                else:  # Normal levels
                    base_glucose = random.randint(80, 120)
                    
                # Add some variability
                glucose_level = base_glucose + random.randint(-15, 15)
                glucose_level = max(70, min(400, glucose_level))  # Clamp to realistic range
                
                glucose_reading = {
                    'timestamp': timestamp.isoformat(),
                    'glucose_mg_dl': glucose_level,
                    'trend': random.choice(['stable', 'rising', 'falling', 'rising_fast', 'falling_fast']),
                    'quality': random.choice(['high', 'medium']),
                    'sensor_id': 'CGM_001'
                }
                glucose_data.append(glucose_reading)
        
        self.test_data['glucose'] = glucose_data
        print(f"[OK] Generated {len(glucose_data)} glucose readings over {days} days")
        return glucose_data
    
    def generate_home_automation_data(self, days=7):
        """Generate home automation event data"""
        print("[AUTOMATION] Generating home automation data...")
        
        base_time = datetime.now() - timedelta(days=days)
        automation_events = []
        
        devices = [
            'living_room_lights', 'kitchen_lights', 'bedroom_lights',
            'thermostat', 'coffee_maker', 'air_purifier',
            'smart_tv', 'door_lock', 'motion_sensor'
        ]
        
        for day in range(days):
            # Morning routine (6-9 AM)
            morning_start = base_time + timedelta(days=day, hours=6)
            for i in range(random.randint(3, 8)):
                event_time = morning_start + timedelta(minutes=random.randint(0, 180))
                device = random.choice(devices)
                
                if 'lights' in device:
                    action = random.choice(['turn_on', 'turn_off', 'dim', 'brighten'])
                elif device == 'thermostat':
                    action = f'set_temperature_{random.randint(68, 75)}F'
                elif device == 'coffee_maker':
                    action = 'brew_coffee'
                else:
                    action = random.choice(['activate', 'deactivate', 'trigger'])
                
                automation_events.append({
                    'timestamp': event_time.isoformat(),
                    'device': device,
                    'action': action,
                    'context': 'morning_routine',
                    'trigger': 'schedule'
                })
            
            # Evening routine (17-22 PM)  
            evening_start = base_time + timedelta(days=day, hours=17)
            for i in range(random.randint(4, 10)):
                event_time = evening_start + timedelta(minutes=random.randint(0, 300))
                device = random.choice(devices)
                
                automation_events.append({
                    'timestamp': event_time.isoformat(),
                    'device': device, 
                    'action': random.choice(['turn_on', 'turn_off', 'activate', 'set_mode']),
                    'context': 'evening_routine',
                    'trigger': random.choice(['motion', 'schedule', 'manual'])
                })
                
            # Random events throughout day
            for i in range(random.randint(5, 15)):
                event_time = base_time + timedelta(
                    days=day, 
                    hours=random.randint(0, 23), 
                    minutes=random.randint(0, 59)
                )
                
                automation_events.append({
                    'timestamp': event_time.isoformat(),
                    'device': random.choice(devices),
                    'action': random.choice(['activate', 'deactivate', 'adjust']),
                    'context': 'automatic',
                    'trigger': random.choice(['sensor', 'schedule', 'condition'])
                })
        
        self.test_data['home_automation'] = automation_events
        print(f"[OK] Generated {len(automation_events)} home automation events over {days} days")
        return automation_events
        
    def analyze_glucose_patterns(self):
        """Analyze glucose data for patterns"""
        print("\n🔍 Analyzing glucose patterns...")
        
        glucose_data = self.test_data.get('glucose', [])
        if not glucose_data:
            print("❌ No glucose data available")
            return {}
            
        # Group by hour of day
        hourly_averages = {}
        for reading in glucose_data:
            hour = datetime.fromisoformat(reading['timestamp']).hour
            if hour not in hourly_averages:
                hourly_averages[hour] = []
            hourly_averages[hour].append(reading['glucose_mg_dl'])
        
        # Calculate averages
        hourly_stats = {}
        for hour, values in hourly_averages.items():
            hourly_stats[hour] = {
                'average': sum(values) / len(values),
                'min': min(values),
                'max': max(values),
                'count': len(values)
            }
        
        # Identify peak hours
        peak_hours = sorted(hourly_stats.items(), key=lambda x: x[1]['average'], reverse=True)[:3]
        low_hours = sorted(hourly_stats.items(), key=lambda x: x[1]['average'])[:3]
        
        analysis = {
            'total_readings': len(glucose_data),
            'average_glucose': sum(r['glucose_mg_dl'] for r in glucose_data) / len(glucose_data),
            'peak_hours': [{'hour': h, 'avg_glucose': stats['average']} for h, stats in peak_hours],
            'lowest_hours': [{'hour': h, 'avg_glucose': stats['average']} for h, stats in low_hours],
            'hourly_stats': hourly_stats
        }
        
        print(f"📈 Average glucose: {analysis['average_glucose']:.1f} mg/dL")
        print(f"📊 Peak hours: {[f'{h}:00 ({avg:.0f} mg/dL)' for h, avg in [(p['hour'], p['avg_glucose']) for p in analysis['peak_hours']]]}")
        
        self.test_data['glucose_analysis'] = analysis
        return analysis
    
    def analyze_home_automation_patterns(self):
        """Analyze home automation patterns"""
        print("\n🏠 Analyzing home automation patterns...")
        
        automation_data = self.test_data.get('home_automation', [])
        if not automation_data:
            print("❌ No automation data available")
            return {}
        
        # Group by hour and device
        hourly_activity = {}
        device_activity = {}
        
        for event in automation_data:
            hour = datetime.fromisoformat(event['timestamp']).hour
            device = event['device']
            
            # Hourly activity
            if hour not in hourly_activity:
                hourly_activity[hour] = []
            hourly_activity[hour].append(event)
            
            # Device activity
            if device not in device_activity:
                device_activity[device] = []
            device_activity[device].append(event)
        
        # Calculate hourly stats
        hourly_stats = {}
        for hour, events in hourly_activity.items():
            hourly_stats[hour] = {
                'event_count': len(events),
                'devices': list(set(e['device'] for e in events)),
                'contexts': list(set(e['context'] for e in events))
            }
        
        # Most active hours and devices
        busiest_hours = sorted(hourly_stats.items(), key=lambda x: x[1]['event_count'], reverse=True)[:3]
        most_active_devices = sorted(device_activity.items(), key=lambda x: len(x[1]), reverse=True)[:5]
        
        analysis = {
            'total_events': len(automation_data),
            'unique_devices': len(device_activity),
            'busiest_hours': [{'hour': h, 'events': stats['event_count']} for h, stats in busiest_hours],
            'most_active_devices': [{'device': device, 'events': len(events)} for device, events in most_active_devices],
            'hourly_stats': hourly_stats
        }
        
        print(f"🎛️ Total automation events: {analysis['total_events']}")
        print(f"📱 Active devices: {analysis['unique_devices']}")
        print(f"⏰ Busiest hours: {[f'{h}:00 ({count} events)' for h, count in [(b['hour'], b['events']) for b in analysis['busiest_hours']]]}")
        
        self.test_data['automation_analysis'] = analysis
        return analysis
    
    def correlate_glucose_and_automation(self):
        """Find correlations between glucose levels and home automation patterns"""
        print("\n🔗 Correlating glucose data with home automation...")
        
        glucose_analysis = self.test_data.get('glucose_analysis', {})
        automation_analysis = self.test_data.get('automation_analysis', {})
        
        if not glucose_analysis or not automation_analysis:
            print("❌ Missing analysis data for correlation")
            return {}
        
        correlations = []
        
        # Compare hourly patterns
        glucose_hourly = glucose_analysis.get('hourly_stats', {})
        automation_hourly = automation_analysis.get('hourly_stats', {})
        
        # Find hours with both high glucose and high automation activity
        for hour in range(24):
            glucose_avg = glucose_hourly.get(hour, {}).get('average', 0)
            automation_events = automation_hourly.get(hour, {}).get('event_count', 0)
            
            if glucose_avg > 0 and automation_events > 0:
                # Calculate correlation strength (simplified)
                correlation_score = min(1.0, (glucose_avg / 150) * (automation_events / 10))
                
                if correlation_score > 0.3:  # Significant correlation threshold
                    correlations.append({
                        'hour': hour,
                        'glucose_avg': glucose_avg,
                        'automation_events': automation_events,
                        'correlation_score': correlation_score,
                        'interpretation': self._interpret_correlation(hour, glucose_avg, automation_events)
                    })
        
        # Sort by correlation strength
        correlations.sort(key=lambda x: x['correlation_score'], reverse=True)
        
        correlation_analysis = {
            'significant_correlations': correlations[:5],  # Top 5
            'total_correlations_found': len(correlations),
            'insights': self._generate_insights(correlations)
        }
        
        print(f"🔍 Found {len(correlations)} significant correlations")
        for corr in correlations[:3]:  # Show top 3
            hour = corr['hour']
            print(f"  • {hour:02d}:00 - Glucose: {corr['glucose_avg']:.0f} mg/dL, "
                  f"Events: {corr['automation_events']}, Score: {corr['correlation_score']:.2f}")
            print(f"    {corr['interpretation']}")
        
        self.test_data['correlation_analysis'] = correlation_analysis
        return correlation_analysis
    
    def _interpret_correlation(self, hour, glucose_avg, automation_events):
        """Generate interpretation for correlation"""
        if 6 <= hour <= 9:
            return f"Morning routine: High glucose ({glucose_avg:.0f}) coincides with {automation_events} automation events (coffee, lights, etc.)"
        elif 12 <= hour <= 14:
            return f"Lunch time: Elevated glucose ({glucose_avg:.0f}) with {automation_events} home adjustments"
        elif 17 <= hour <= 21:
            return f"Evening routine: Glucose spike ({glucose_avg:.0f}) aligns with {automation_events} evening automation activities"
        else:
            return f"Off-peak correlation: Glucose level {glucose_avg:.0f} mg/dL with {automation_events} automation events"
    
    def _generate_insights(self, correlations):
        """Generate actionable insights from correlations"""
        insights = []
        
        if correlations:
            # Morning insights
            morning_corrs = [c for c in correlations if 6 <= c['hour'] <= 9]
            if morning_corrs:
                insights.append("🌅 Morning glucose spikes correlate with automation activity - consider delayed coffee brewing")
            
            # Evening insights  
            evening_corrs = [c for c in correlations if 17 <= c['hour'] <= 21]
            if evening_corrs:
                insights.append("🌆 Evening routine automation coincides with glucose elevation - timing of meals matters")
            
            # High correlation insights
            high_corrs = [c for c in correlations if c['correlation_score'] > 0.7]
            if high_corrs:
                insights.append(f"⚡ {len(high_corrs)} time periods show strong glucose-automation correlation")
        
        if not insights:
            insights.append("📊 No strong patterns detected - may need more data or different analysis approach")
        
        return insights
    
    def create_context_federation_task(self):
        """Create a ClaudeQueue task to demonstrate Context Federation System"""
        print("\n📋 Creating Context Federation System demonstration task...")
        
        # Prepare context data for the task
        context_data = {
            'glucose_summary': {
                'total_readings': len(self.test_data.get('glucose', [])),
                'average_glucose': self.test_data.get('glucose_analysis', {}).get('average_glucose', 0),
                'peak_hours': self.test_data.get('glucose_analysis', {}).get('peak_hours', [])[:3]
            },
            'automation_summary': {
                'total_events': len(self.test_data.get('home_automation', [])),
                'busiest_hours': self.test_data.get('automation_analysis', {}).get('busiest_hours', [])[:3],
                'active_devices': self.test_data.get('automation_analysis', {}).get('most_active_devices', [])[:3]
            },
            'correlations': self.test_data.get('correlation_analysis', {}).get('significant_correlations', [])[:3],
            'insights': self.test_data.get('correlation_analysis', {}).get('insights', [])
        }
        
        task_prompt = f"""
Context Federation System Test - Glucose & Home Automation Analysis

You are testing a Context Federation System that correlates health data with home automation patterns.

GLUCOSE DATA CONTEXT:
- Total readings: {context_data['glucose_summary']['total_readings']}
- Average glucose: {context_data['glucose_summary']['average_glucose']:.1f} mg/dL  
- Peak hours: {context_data['glucose_summary']['peak_hours']}

HOME AUTOMATION CONTEXT:
- Total events: {context_data['automation_summary']['total_events']}
- Busiest hours: {context_data['automation_summary']['busiest_hours']}
- Most active devices: {context_data['automation_summary']['active_devices']}

CORRELATION ANALYSIS:
{json.dumps(context_data['correlations'], indent=2)}

INSIGHTS DISCOVERED:
{chr(10).join(f"• {insight}" for insight in context_data['insights'])}

TASK: Analyze this federated context data and provide:
1. Assessment of glucose-automation correlation patterns
2. Recommendations for home automation timing based on glucose patterns  
3. Suggestions for health-aware smart home automation rules
4. Evaluation of the Context Federation System effectiveness

Focus on how cross-context data federation enables insights that wouldn't be possible with isolated data analysis.
"""

        # Create task in database
        task_id = self.db.create_task(
            name="Context Federation System - Glucose/Automation Analysis",
            prompt=task_prompt,
            description="Test Context Federation System with glucose monitoring and home automation correlation analysis",
            project_context="medical",
            priority=4,
            queue_type="planning", 
            shortcode="CFG1",
            agent_type="researcher",
            tags=["context_federation", "glucose_analysis", "home_automation", "correlation", "health_tech"],
            conversation_context=context_data
        )
        
        print(f"✅ Created Context Federation task with ID: {task_id}")
        print(f"📝 Shortcode: CFG1 (Context Federation Glucose #1)")
        print(f"🎯 Task demonstrates cross-context correlation between health and automation data")
        
        return task_id, context_data
    
    def run_full_test(self):
        """Run complete Context Federation System test"""
        print("🚀 Starting Context Federation System Test")
        print("=" * 60)
        
        # Generate test data
        self.generate_glucose_data(days=7)
        self.generate_home_automation_data(days=7)
        
        # Analyze patterns
        self.analyze_glucose_patterns()
        self.analyze_home_automation_patterns() 
        
        # Find correlations
        self.correlate_glucose_and_automation()
        
        # Create demonstration task
        task_id, context_data = self.create_context_federation_task()
        
        print("\n" + "=" * 60)
        print("🎉 Context Federation System Test Complete!")
        print(f"📋 Task ID: {task_id}")
        print(f"🔧 Ready to execute with ClaudeQueue")
        print(f"💡 Demonstrates federated analysis across glucose monitoring and home automation domains")
        
        return {
            'task_id': task_id,
            'test_data': self.test_data,
            'context_summary': context_data
        }

def main():
    """Main test execution"""
    tester = ContextFederationTester()
    results = tester.run_full_test()
    
    # Save test results for reference
    results_file = Path("test_results_context_federation.json")
    with open(results_file, 'w') as f:
        json.dump(results, f, indent=2, default=str)
    
    print(f"\n📄 Test results saved to: {results_file}")
    return results

if __name__ == "__main__":
    main()